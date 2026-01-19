import os, torch
import asyncio
from langchain_community.vectorstores import FAISS
from langchain.embeddings.base import Embeddings

from google import genai
from google.genai import types
from transformers import AutoModel, AutoTokenizer
from dotenv import load_dotenv
load_dotenv()

os.environ['KMP_DUPLICATE_LIB_OK']='True'


CHARACTER_DIR = os.getenv("CHARACTER_DIR")

GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")


def embed_texts(texts, batch_size=16):
    embeddings_list = []
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        tokens = tokenizer(batch_texts, padding=True, truncation=True, return_tensors='pt', max_length=8192)
        tokens = {k: v.to("cpu") for k, v in tokens.items()}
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


async def apply_character(chat, description, reference):


    client = genai.Client(api_key = GOOGLE_GEMINI_API_KEY)

    system_inst = f"""다음 입력을 아래 캐릭터의 말투를 흉내내어 바꾸세요.
발화하는 대상은 '선생님'입니다.
    
<description>

{description}

</description>

<example_script>

{reference}

</example_script>

"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            system_instruction=system_inst),
        contents=chat
    )

    return response.text

if __name__ == "__main__":

    model_name = 'dragonkue/snowflake-arctic-embed-l-v2.0-ko'
    local_dir = "/Users/easy9702/Dev/model/snowflake-arctic-embed-l-v2.0-ko"
    tokenizer = AutoTokenizer.from_pretrained(local_dir,
                                    local_files_only = True)
    model = AutoModel.from_pretrained(local_dir, 
                                    add_pooling_layer=False,
                                    local_files_only = True
                                    )
    model.eval()
    embeddings = HFEmbeddings()
    
    new_vectorstore = FAISS.load_local(
        os.path.join(CHARACTER_DIR, "style", 'VectorDB'),
        embeddings,
        allow_dangerous_deserialization=True
    )

    # 예시 검색
    query = "오늘 날씨는 맑음이지만 오후에는 비가 내릴 수 있습니다."
    results = new_vectorstore.similarity_search(query, k=3)
    reference = ""
    for r in results:
        reference += r.page_content

    description = ""

    with open(os.path.join(CHARACTER_DIR, "style", "description.txt"), "r") as f:
        description = f.read()


    chat = asyncio.run(apply_character(query, description, reference))

    print(chat)