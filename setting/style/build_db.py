import os
import torch
import csv
import argparse
from pathlib import Path
from transformers import AutoModel, AutoTokenizer
from langchain.docstore.document import Document
from langchain_community.vectorstores import FAISS
from langchain.embeddings.base import Embeddings
from datetime import datetime
from tqdm import tqdm
from dotenv import load_dotenv
load_dotenv()

CHARACTER_DIR = os.getenv("CHARACTER_DIR")

parser = argparse.ArgumentParser()

parser.add_argument("-a", "--action", type = str, dest="action", action="store", default = "replace")

args = parser.parse_args()

action = args.action
data_core_dir = CHARACTER_DIR#args.dir
style_dir_path = os.path.join(data_core_dir, "style")
raw_data_dir_path = os.path.join(data_core_dir, "style", "raw_data")
raw_data_dir = Path(raw_data_dir_path)
device = 'cpu'

def embed_texts(texts, batch_size=16):
    embeddings_list = []
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        tokens = tokenizer(batch_texts, padding=True, truncation=True, return_tensors='pt', max_length=8192)
        tokens = {k: v.to(device) for k, v in tokens.items()}
        with torch.no_grad():
            emb = model(**tokens)[0][:, 0]  # CLS 토큰 사용
            emb = torch.nn.functional.normalize(emb, p=2, dim=1)  # L2 정규화
            embeddings_list.extend(emb.cpu().numpy())
    return embeddings_list

class HFEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return embed_texts(texts)
    def embed_query(self, text):
        return embed_texts([text])[0]

if __name__ == "__main__":
    # Load the model
    # Please use bf16 when inferring with half precision
    model_name = 'dragonkue/snowflake-arctic-embed-l-v2.0-ko'
    local_dir = "/Users/easy9702/Dev/model/snowflake-arctic-embed-l-v2.0-ko"
    tokenizer = AutoTokenizer.from_pretrained(local_dir,
                                    local_files_only = True)
    model = AutoModel.from_pretrained(local_dir, 
                                    add_pooling_layer=False,
                                    local_files_only = True
                                    )
    model.eval()


    hf_embeddings = HFEmbeddings()

    csv_path = os.path.join(style_dir_path, "embedding_db.csv")

    if args.action == "update":

        if not os.path.exists(csv_path):
            args.action = "replace"
            os.makedirs(style_dir_path, exist_ok=True)  # 디렉토리 없으면 생성
            with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                # 필요한 컬럼명을 헤더로 넣기 (예: id, text, vector)
                writer.writerow(["idx","file_name", "first_embed_date", "embed_update_date"])

        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            existing_rows = list(reader)
            existing_files = set(row["file_name"] for row in existing_rows)

        chunks = []
        
        with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            now = datetime.now()
            # 하위 폴더까지 포함하려면
            for file_path in raw_data_dir.rglob("*"):
                if file_path.is_file() and (str(file_path) not in existing_files):
                    with open(file_path, "r") as f:
                        data = f.read()   # 파일 전체 내용을 문자열로 읽음
                        chunks.append(Document(page_content=data))
                    writer.writerow(["idx",file_path, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")])
                    print(file_path)
        if len(chunks) > 0:
            vectorstore = FAISS.from_documents(chunks, hf_embeddings)
            vectorstore.save_local(os.path.join(data_core_dir, "style", "VectorDB"))

        
        pass
    elif args.action == "replace":

        with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            # 필요한 컬럼명을 헤더로 넣기 (예: id, text, vector)
            writer.writerow(["idx","file_name", "first_embed_date", "embed_update_date"])
        
            chunks = []

            now = datetime.now()
            # 하위 폴더까지 포함하려면
            for file_path in raw_data_dir.rglob("*"):
                if file_path.is_file():
                    with open(file_path, "r") as f:
                        data = f.read()   # 파일 전체 내용을 문자열로 읽음
                        chunks.append(Document(page_content=data))
                    writer.writerow(["idx",file_path, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")])

                    print(file_path)
            
            vectorstore = FAISS.from_documents(chunks, hf_embeddings)
            vectorstore.save_local(os.path.join(data_core_dir, "style", "VectorDB"))
        pass
    else:
        raise ValueError("Argument action is not valid")

