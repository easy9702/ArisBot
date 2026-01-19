import os, json, re
from dotenv import load_dotenv
from functions.retrieve import build_faiss_db

load_dotenv()

CHARACTER_DIR = os.getenv("CHARACTER_DIR")

memory_path = os.path.join(CHARACTER_DIR, "memory", "raw_data")
#short_term_memory_path = os.path.join(CHARACTER_DIR, "memory", "raw_data", "short.json")


MAX_CHAT_LOG_NUM=50

async def load_short_term_memory(user_id = None):

    if user_id:
        short_term_memory_path = os.path.join(memory_path, user_id, "short.json")
    else:
        short_term_memory_path = os.path.join(memory_path, "short.json")

    if not os.path.exists(short_term_memory_path):
        return []
    else:
        with open(short_term_memory_path, 'r', encoding='utf-8') as f:
            data = json.load(f)  
            return data

async def save_memory(chat_history, user_id = None):
    if user_id:
        short_term_memory_path = os.path.join(memory_path, user_id, "short.json")
        os.makedirs(os.path.join(memory_path, user_id), exist_ok = True)
    else:
        short_term_memory_path = os.path.join(memory_path, "short.json")

    if (not os.path.exists(short_term_memory_path))or (os.path.exists(short_term_memory_path) and len(chat_history) < MAX_CHAT_LOG_NUM):
         with open(short_term_memory_path, 'w', encoding='utf-8') as f:
            json.dump(chat_history, f, ensure_ascii=False, indent=4)
    
    else:

        long_term_mem_path = create_next_md_file(os.path.join(memory_path, user_id))

        long_term_mem = ""
        with open(long_term_mem_path, "w") as f:
            for idx, chat_log in enumerate(chat_history):
                if idx > MAX_CHAT_LOG_NUM * 0.6: break

                if chat_log["role"] == "user":
                    role = "선생님"
                elif chat_log["role"] == "assistant":
                    role = os.path.basename(CHARACTER_DIR)
                long_term_mem += f"`{role}` : `{chat_log["content"]}`\n"
                f.write(long_term_mem)
            
        os.makedirs(os.path.join(CHARACTER_DIR, "memory", "VectorDB", user_id), exist_ok=True)
        await build_faiss_db(
            os.path.join(CHARACTER_DIR, "memory", "raw_data", user_id),
            os.path.join(CHARACTER_DIR, "memory", "VectorDB", user_id)
        )
        with open(short_term_memory_path, 'w', encoding='utf-8') as f:
            json.dump(chat_history[MAX_CHAT_LOG_NUM//2:], f, ensure_ascii=False, indent=4)

    return chat_history

def create_next_md_file(memory_dir_path):
    # 파일 리스트 가져오기
    files = os.listdir(memory_dir_path)
    
    # long_term_####.md 형식에 맞는 파일만 필터링
    pattern = re.compile(r"long_term_(\d{4})\.md")
    indices = []
    
    for f in files:
        match = pattern.match(f)
        if match:
            indices.append(int(match.group(1)))
    
    # 다음 인덱스 결정
    next_index = max(indices, default=0) + 1
    next_filename = f"long_term_{next_index:04d}.md"
    next_file_path = os.path.join(memory_dir_path, next_filename)
    
    # 파일 생성
    with open(next_file_path, "w", encoding="utf-8") as f:
        f.write("")  # 빈 파일 생성, 필요시 초기 내용 작성 가능
    
    return next_file_path