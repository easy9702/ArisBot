import os, csv
import argparse
import time
import numpy as np
from tqdm import tqdm
from datetime import datetime
from pathlib import Path
from google import genai
from google.genai import types
import faiss
from dotenv import load_dotenv
load_dotenv()

CHARACTER_DIR = os.getenv("CHARACTER_DIR")
GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")

parser = argparse.ArgumentParser()

parser.add_argument("-a", "--action", type = str, dest="action", action="store", default = "replace")
args = parser.parse_args()


client = genai.Client(api_key = GOOGLE_GEMINI_API_KEY)

action = args.action
data_core_dir = CHARACTER_DIR#args.dir
style_dir_path = os.path.join(data_core_dir, "style")
raw_data_dir_path = os.path.join(data_core_dir, "style", "chunk")
raw_data_dir = Path(raw_data_dir_path)
device = 'cpu'

def embedding(target_doc):
    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents= target_doc,
        config = types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT")
    )
    query_vector = result.embeddings[0].values

    return query_vector


if __name__ == "__main__":

    csv_path = os.path.join(style_dir_path, "embedding_db.csv")


    if args.action == "test":
        index = faiss.read_index(os.path.join(data_core_dir, "style", "VectorDB", "embeddings.index"))
        texts = np.load(os.path.join(data_core_dir, "style", "VectorDB", "texts.npy"), allow_pickle=True).tolist()

        query = "방주를 파괴하려면 어떻게 해야해?"
        result = client.models.embed_content(
                model="gemini-embedding-001",
                contents= query,
                config = types.EmbedContentConfig(task_type="QUESTION_ANSWERING")
            )

        query_vector = np.array(result.embeddings[0].values).astype("float32").reshape(1, -1)

        distances, indices = index.search(query_vector, k=3)
        print("🔍 Query:", query)
        for i, idx in enumerate(indices[0]):
            print(f"{i+1}. {texts[idx]} (distance={distances[0][i]:.4f})")
    elif args.action == "replace":

        with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            # 필요한 컬럼명을 헤더로 넣기 (예: id, text, vector)
            writer.writerow(["idx","file_name", "first_embed_date", "embed_update_date"])
        
            vectors = []
            texts = []

            # 하위 폴더까지 포함하려면
            for file_path in tqdm(list(raw_data_dir.rglob("*"))):
                if file_path.is_file():
                    with open(file_path, "r") as f:
                        data = f.read()   # 파일 전체 내용을 문자열로 읽음
                        emb_vec = embedding(data)
                        vectors.append(emb_vec)
                        texts.append(data)
                    now = datetime.now()
                    writer.writerow(["idx",file_path, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")])
                    time.sleep(0.62)
            
        embedding_matrix = np.array(vectors).astype("float32")
        dimension = embedding_matrix.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embedding_matrix)
        faiss.write_index(index, os.path.join(data_core_dir, "style", "VectorDB", "embeddings.index"))
        np.save(os.path.join(data_core_dir, "style", "VectorDB", "texts.npy"), np.array(texts))
        pass
    else:
        raise ValueError("Argument action is not valid")

