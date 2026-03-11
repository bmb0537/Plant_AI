import logging
import os

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("logs/plant-ai.log"),
        logging.StreamHandler(),           # 同时输出到终端
    ]
)

logger = logging.getLogger("plant-ai")
