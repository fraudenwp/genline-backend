"""
Seed pre-built automation templates for a user.
Each template contains 2 image-generator blocks (qwen + nano-banana-pro).
"""

from typing import List
from uuid import uuid4

from sqlalchemy import select

from src.tasks.taskiq_setup import broker
from src.models.database import db
from src.models.sqlmodels.automation import (
    Automation,
    AutomationBlock,
    AutomationBlockConnection,
)
from src.models.sqlmodels.user import User
from src.utils.logger import logger


# ---------------------------------------------------------------------------
# Template definitions
# Each template describes:
#   - name / description
#   - blocks: ordered list of block definitions (type + config)
#   - connections: list of (from_index, to_index) pairs referencing blocks list
# ---------------------------------------------------------------------------

TEMPLATES = [
    {
        "name": "Ürün Fotoğrafçılığı (Şablon)",
        "description": "Profesyonel ürün fotoğrafları ve videoları üretin. İki farklı model ile sonuçları karşılaştırın.",
        "blocks": [
            {
                "type": "input",
                "config": {
                    "structuredInput": {
                        "prompt": "Beyaz arka plan üzerinde şık bir ürün fotoğrafı"
                    }
                },
            },
            {
                "type": "prompt-enhancer",
                "config": {"structuredInput": {}},
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "1:1",
                        "style": "photorealistic",
                        "lighting": "studio",
                        "camera": "close_up",
                        "mood": "bright",
                        "colorPalette": "warm",
                        "negativePrompt": "blurry, low quality, distorted",
                    }
                },
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "nano-banana-pro"}},
            },
            {
                "type": "background-remove",
                "config": {"structuredInput": {}},
            },
            {
                "type": "background-remove",
                "config": {"structuredInput": {}},
            },
            {
                "type": "video-generator",
                "config": {"structuredInput": {}},
            },
        ],
        "connections": [
            (0, 1),  # input → prompt-enhancer
            (1, 2),  # prompt-enhancer → style
            (2, 3),  # style → image-generator (qwen)
            (2, 4),  # style → image-generator (nano-banana-pro)
            (3, 5),  # image-generator (qwen) → background-remove
            (4, 6),  # image-generator (nano) → background-remove
            (2, 7),  # style → video-generator
        ],
    },
    {
        "name": "Sinematik Sahne (Şablon)",
        "description": "Film gibi epik sahneler ve videolar oluşturun. Prompt geliştirici ile daha etkileyici sonuçlar alın.",
        "blocks": [
            {
                "type": "input",
                "config": {
                    "structuredInput": {
                        "prompt": "Epik bir şehir manzarası, gün batımı"
                    }
                },
            },
            {
                "type": "prompt-enhancer",
                "config": {"structuredInput": {}},
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "16:9",
                        "style": "cinematic",
                        "lighting": "dramatic",
                        "camera": "wide_angle",
                        "mood": "dark",
                        "colorPalette": "warm",
                        "negativePrompt": "cartoon, anime, sketch, blurry",
                    }
                },
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "16:9",
                        "style": "cinematic",
                        "lighting": "golden_hour",
                        "camera": "birds_eye",
                        "mood": "bright",
                        "colorPalette": "vivid",
                        "negativePrompt": "cartoon, anime, sketch, blurry",
                    }
                },
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "nano-banana-pro"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "video-generator",
                "config": {"structuredInput": {}},
            },
            {
                "type": "video-generator",
                "config": {"structuredInput": {}},
            },
        ],
        "connections": [
            (0, 1),  # input → prompt-enhancer
            (1, 2),  # prompt-enhancer → style (dark)
            (1, 3),  # prompt-enhancer → style (bright)
            (2, 4),  # style (dark) → image-generator (qwen)
            (2, 5),  # style (dark) → image-generator (nano)
            (3, 6),  # style (bright) → image-generator (qwen)
            (2, 7),  # style (dark) → video-generator
            (3, 8),  # style (bright) → video-generator
        ],
    },
    {
        "name": "Dijital Sanat (Şablon)",
        "description": "Yaratıcı dijital sanat eserleri ve animasyonlar üretin. Canlı renkler ve soyut kompozisyonlar.",
        "blocks": [
            {
                "type": "input",
                "config": {
                    "structuredInput": {
                        "prompt": "Soyut geometrik şekiller ve canlı renkler"
                    }
                },
            },
            {
                "type": "prompt-enhancer",
                "config": {"structuredInput": {}},
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "1:1",
                        "style": "digital-art",
                        "lighting": "neon",
                        "camera": "wide_angle",
                        "mood": "vibrant",
                        "colorPalette": "neon",
                        "negativePrompt": "photorealistic, boring, dull",
                    }
                },
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "9:16",
                        "style": "3d-render",
                        "lighting": "neon",
                        "camera": "close_up",
                        "mood": "futuristic",
                        "colorPalette": "neon",
                        "negativePrompt": "photorealistic, boring, dull",
                    }
                },
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "nano-banana-pro"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "nano-banana-pro"}},
            },
            {
                "type": "video-generator",
                "config": {"structuredInput": {}},
            },
        ],
        "connections": [
            (0, 1),
            (1, 2),  # prompt-enhancer → style (digital-art)
            (1, 3),  # prompt-enhancer → style (3d-render)
            (2, 4),  # style (digital) → image-gen (qwen)
            (2, 5),  # style (digital) → image-gen (nano)
            (3, 6),  # style (3d) → image-gen (qwen)
            (3, 7),  # style (3d) → image-gen (nano)
            (2, 8),  # style (digital) → video-generator
        ],
    },
    {
        "name": "Anime Portresi (Şablon)",
        "description": "Anime tarzı karakter portreleri ve animasyonlar oluşturun. İki model karşılaştırmasıyla en iyiyi seçin.",
        "blocks": [
            {
                "type": "input",
                "config": {
                    "structuredInput": {
                        "prompt": "Anime tarzı genç bir kahraman karakteri"
                    }
                },
            },
            {
                "type": "prompt-enhancer",
                "config": {"structuredInput": {}},
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "9:16",
                        "style": "anime",
                        "lighting": "soft",
                        "camera": "close_up",
                        "mood": "vibrant",
                        "colorPalette": "vivid",
                        "negativePrompt": "photorealistic, ugly, deformed",
                    }
                },
            },
            {
                "type": "style",
                "config": {
                    "structuredInput": {
                        "aspectRatio": "1:1",
                        "style": "anime",
                        "lighting": "dramatic",
                        "camera": "medium_shot",
                        "mood": "dark",
                        "colorPalette": "cool",
                        "negativePrompt": "photorealistic, ugly, deformed",
                    }
                },
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "nano-banana-pro"}},
            },
            {
                "type": "image-generator",
                "config": {"structuredInput": {"model": "qwen"}},
            },
            {
                "type": "background-remove",
                "config": {"structuredInput": {}},
            },
            {
                "type": "video-generator",
                "config": {"structuredInput": {}},
            },
            {
                "type": "video-generator",
                "config": {"structuredInput": {}},
            },
        ],
        "connections": [
            (0, 1),  # input → prompt-enhancer
            (1, 2),  # prompt-enhancer → style (vibrant)
            (1, 3),  # prompt-enhancer → style (dark)
            (2, 4),  # style (vibrant) → image-gen (qwen)
            (2, 5),  # style (vibrant) → image-gen (nano)
            (3, 6),  # style (dark) → image-gen (qwen)
            (4, 7),  # image-gen → background-remove
            (2, 8),  # style (vibrant) → video-generator
            (3, 9),  # style (dark) → video-generator
        ],
    },
]


@broker.task
async def seed_templates_task(user_id: str):
    """
    Create pre-built automation templates for the given user.
    Skips templates the user already has (matched by name).
    """
    async with db.get_long_running_session_context() as session:
        # Verify user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Fetch existing automation names to avoid duplicates
        existing_result = await session.execute(
            select(Automation.name).where(Automation.user_id == user_id)
        )
        existing_names = {row[0] for row in existing_result.fetchall()}

        created: List[str] = []

        for template in TEMPLATES:
            if template["name"] in existing_names:
                logger.info(
                    f"Template '{template['name']}' already exists for user {user_id}, skipping"
                )
                continue

            # 1. Create automation
            automation = Automation(
                id=str(uuid4()),
                name=template["name"],
                description=template["description"],
                user_id=user_id,
            )
            session.add(automation)
            await session.flush()  # get automation.id without committing

            # 2. Create blocks and remember their IDs by index
            block_ids: List[str] = []
            for block_def in template["blocks"]:
                block = AutomationBlock(
                    id=str(uuid4()),
                    type=block_def["type"],
                    config=block_def["config"],
                    automation_id=automation.id,
                )
                session.add(block)
                block_ids.append(block.id)

            await session.flush()

            # 3. Create connections
            for from_idx, to_idx in template["connections"]:
                connection = AutomationBlockConnection(
                    id=str(uuid4()),
                    from_block_id=block_ids[from_idx],
                    to_block_id=block_ids[to_idx],
                )
                session.add(connection)

            await session.commit()
            created.append(template["name"])
            logger.info(f"Created template '{template['name']}' for user {user_id}")

        logger.info(f"Seed templates done for user {user_id}: created={created}")
        return {"user_id": user_id, "created": created}
