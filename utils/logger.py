import os
import logging
from dotenv import load_dotenv

load_dotenv()

LOG_PATH = os.getenv("LOG_FILE_PATH", "./")

def mcp_server_logger(log_file_path = 'default_log_file.log', logger_name = "MCPServerLogger", logging_level = 'DEBUG'):
    
    log_level = getattr(logging, logging_level.upper(), 'INFO')
    
    logger = logging.getLogger(logger_name)
    logger.setLevel(log_level)
    
    
    if not logger.handlers:  # ✅ 이미 핸들러가 있으면 새로 추가하지 않음
        # 핸들러: 콘솔 + 파일
        console_handler = logging.StreamHandler()
        file_handler = logging.FileHandler(log_file_path)
        
            # 포맷 지정
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s")
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)

        # 로거에 핸들러 추가
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
        
    return logger
    
    
if __name__=="__main__":    
    
    logger_ = report_server_logger(LOG_PATH)
           # 로그 남기기
    logger_.info("이건 콘솔과 파일 둘 다에 기록됩니다.")
    logger = report_server_logger(LOG_PATH, "hoho")
           # 로그 남기기
    logger.info("이건 콘솔과 파일 둘 다에 기록됩니다.")
    