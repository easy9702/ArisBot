import os, csv
import faiss
import numpy as np
from pathlib import Path
from tqdm import tqdm
from datetime import datetime

from dotenv import load_dotenv
from utils.util import async_post

load_dotenv()

CHARACTER_DIR = os.getenv("CHARACTER_DIR")
GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")
GOOGLE_EMBEDDING_URL = os.getenv("GOOGLE_EMBEDDING_URL")
GOOGLE_EMBEDDING_MODEL = os.getenv("GOOGLE_EMBEDDING_MODEL")

wiki_dir_path = os.path.join("/Users/easy9702/Dev/collect_db", "namuwiki", "BlueArchieve", "endpoint", "embedding")

async def embedding(sentence):

    headers = {
        "x-goog-api-key": GOOGLE_GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "model" : GOOGLE_EMBEDDING_MODEL,
        "content": {
            "parts": [
                { "text": sentence }
            ]
        },
        "task_type": "RETRIEVAL_DOCUMENT",
    }

    result = await async_post(GOOGLE_EMBEDDING_URL, payload, headers)

    query_vector = np.array(result["embedding"]["values"]).astype("float32").reshape(1, -1)

    return query_vector


def load_filenames(csv_path):
    names = set()
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            names.add(row["file_name"])
    return names

async def build_faiss_db(
        raw_data_dir,
        vector_db_dir
):
    
    raw_data_dir = Path(raw_data_dir)
    csv_path = os.path.join(vector_db_dir, "embedding_db.csv")
    embedding_path = os.path.join(vector_db_dir, "embeddings.index")
    chunk_path = os.path.join(vector_db_dir, "texts.npy")

    vectors = []
    texts = []

    if not os.path.exists(embedding_path):

        with open(csv_path, mode = "w", newline = "", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["idx","file_name", "first_embed_date", "embed_update_date"])

            for file_path in tqdm(list(raw_data_dir.rglob("*"))):
                if file_path.is_file():
                    with open(file_path, "r") as f:
                        data = f.read()   # 파일 전체 내용을 문자열로 읽음
                        emb_vec = await embedding(data)
                        vectors.append(emb_vec.reshape(-1))
                        texts.append(data)
                    now = datetime.now()
                    writer.writerow(["idx",file_path, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")])
                    #time.sleep(0.62)
            embedding_matrix = np.stack(vectors, axis=0)
            dimension = embedding_matrix.shape[1]
            index = faiss.IndexFlatL2(dimension)
            index.add(embedding_matrix)
            faiss.write_index(index, embedding_path)
            np.save(chunk_path, np.array(texts))
    else:
        chunk_file_names = load_filenames(csv_path)
        index = faiss.read_index(embedding_path)
        texts = np.load(chunk_path, allow_pickle=True).tolist()
        
        with open(csv_path, mode = "a", newline = "", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)

            for file_path in list(raw_data_dir.rglob("*")):
                if file_path.is_file() and (file_path.as_posix() not in chunk_file_names):
                    with open(file_path, "r") as f:
                        data = f.read()
                        emb_vec = await embedding(data)
                        vectors.append(emb_vec.reshape(-1))
                        texts.append(data)
                    now = datetime.now()
                    writer.writerow(["idx",file_path, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")])
                    #time.sleep(0.62)

            if len(vectors) > 0:
                embedding_matrix = np.stack(vectors, axis=0)
                index.add(embedding_matrix)
                faiss.write_index(index, embedding_path)
                np.save(chunk_path, np.array(texts))

    return 0


async def embedding_question(question):

    headers = {
        "x-goog-api-key": GOOGLE_GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "model" : GOOGLE_EMBEDDING_MODEL,
        "content": {
            "parts": [
                { "text": question }
            ]
        },
        "task_type": "QUESTION_ANSWERING",
    }

    result = await async_post(GOOGLE_EMBEDDING_URL, payload, headers)

    query_vector = np.array(result["embedding"]["values"]).astype("float32").reshape(1, -1)

    return result["embedding"]["values"]

async def retrieve_memory(question, user_id):
    raise NotImplementedError("Not implemented")

    index = faiss.read_index(os.path.join(CHARACTER_DIR, "memory","VectorDB", str(user_id), "embeddings.index"))
    texts = np.load(os.path.join(CHARACTER_DIR, "memory", "VectorDB", str(user_id), "texts.npy"), allow_pickle=True).tolist()

    headers = {
        "x-goog-api-key": GOOGLE_GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "model" : GOOGLE_EMBEDDING_MODEL,
        "content": {
            "parts": [
                { "text": question }
            ]
        },
        "task_type": "QUESTION_ANSWERING",
    }

    result = await async_post(GOOGLE_EMBEDDING_URL, payload, headers)

    query_vector = np.array(result["embedding"]["values"]).astype("float32").reshape(1, -1)

    distances, indices = index.search(query_vector, k=3)

    description_path = os.path.join(CHARACTER_DIR, "memory","description.md")

    with open(description_path, "r") as f:
        chat_description = f.read()
    
    for i, idx in enumerate(indices[0]):
        return {
            "description" : chat_description,
            "chat_example" : texts[idx]
        }



async def retrieve_chat_style(question, user_id = None):

    headers = {
        "x-goog-api-key": GOOGLE_GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "model" : GOOGLE_EMBEDDING_MODEL,
        "content": {
            "parts": [
                { "text": question }
            ]
        },
        "task_type": "QUESTION_ANSWERING",
    }

    result = await async_post(GOOGLE_EMBEDDING_URL, payload, headers)

    query_vector = np.array(result["embedding"]["values"]).astype("float32").reshape(1, -1)


    # character memory
    index = faiss.read_index(os.path.join(CHARACTER_DIR, "style","VectorDB", "embeddings.index"))
    texts = np.load(os.path.join(CHARACTER_DIR, "style","VectorDB", "texts.npy"), allow_pickle=True).tolist()
    distances, indices = index.search(query_vector, k=3)

    char_memory = ""
    for i, idx in enumerate(indices[0]):
        char_memory += texts[idx]
        char_memory += "\n\n"


    # wiki memory
    index = faiss.read_index(os.path.join(wiki_dir_path, "embeddings.index"))
    texts = np.load(os.path.join(wiki_dir_path, "texts.npy"), allow_pickle=True).tolist()
    distances, indices = index.search(query_vector, k=3)

    wiki_result = ""
    for i, idx in enumerate(indices[0]):
        wiki_result += texts[idx]
        wiki_result += "\n\n======================================================"

    print(wiki_result)
    # chatting memory

    index = faiss.read_index(os.path.join(CHARACTER_DIR, "memory","VectorDB", user_id, "embeddings.index"))
    texts = np.load(os.path.join(CHARACTER_DIR, "memory","VectorDB", user_id, "texts.npy"), allow_pickle=True).tolist()

    if len(texts) > 0:
        distances, indices = index.search(query_vector, k=2)

        chat_memory = ""
        for i, idx in enumerate(indices[0]):
            chat_memory += texts[idx]
            chat_memory += "\n\n"

    # chat_description
    description_path = os.path.join(CHARACTER_DIR, "style","description.md")

    with open(description_path, "r") as f:
        chat_description = f.read()

    
    return {
        "description" : chat_description,
        "character_memory" : char_memory,
        "wiki_result" : wiki_result,
        "chat_memory" : chat_memory
    }