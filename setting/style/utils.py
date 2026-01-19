import os
import torch
from dotenv import load_dotenv
load_dotenv()

DEVICE = os.getenv("DEVICE")


def embed_texts(texts, model, tokenizer, batch_size=16):
    embeddings_list = []
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        tokens = tokenizer(batch_texts, padding=True, truncation=True, return_tensors='pt', max_length=8192)
        tokens = {k: v.to(DEVICE) for k, v in tokens.items()}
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