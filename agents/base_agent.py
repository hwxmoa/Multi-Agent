"""
Agent 基类
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from loguru import logger
from langchain_openai import ChatOpenAI
from config import settings


class BaseAgent(ABC):
    """Agent 基类"""

    def __init__(self, name: str, model: Optional[ChatOpenAI] = None):
        self.name = name
        self.llm = model or ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.1
        )
        logger.info(f"Agent [{self.name}] 初始化完成")

    @abstractmethod
    async def process(self, input_data: Any) -> Any:
        """处理输入数据"""
        pass

    async def _call_llm(self, prompt: str, system_message: str = "") -> str:
        """调用LLM"""
        from langchain.schema import SystemMessage, HumanMessage

        messages = []
        if system_message:
            messages.append(SystemMessage(content=system_message))
        messages.append(HumanMessage(content=prompt))

        response = await self.llm.ainvoke(messages)
        return response.content

    def log_step(self, step_name: str, details: Dict = None):
        """记录步骤"""
        logger.info(f"[{self.name}] {step_name} - {details}")