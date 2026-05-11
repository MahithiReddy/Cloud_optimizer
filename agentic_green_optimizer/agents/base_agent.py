"""
BASE AGENT - Common utilities for all agents

Shared LLM initialization and base functionality.
"""

import os
import json
import logging
from typing import Dict, Any
from langchain_openai import ChatOpenAI, AzureChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain.memory import ConversationBufferMemory

logger = logging.getLogger(__name__)


def get_llm():
    """Initialize LLM (Azure OpenAI or OpenAI)."""
    if os.getenv('AZURE_OPENAI_API_KEY'):
        # Azure OpenAI configuration
        deployment_name = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME')
        if not deployment_name:
            logger.warning("  AZURE_OPENAI_DEPLOYMENT_NAME not set. This will likely cause 404 errors.")
            logger.warning("Please set AZURE_OPENAI_DEPLOYMENT_NAME to your Azure deployment (e.g., 'gpt-4-deployment')")
            logger.warning("Or remove AZURE_OPENAI_API_KEY to use standard OpenAI instead.")
            deployment_name = 'gpt-4'  # Will fail but gives clear error message
        
        return AzureChatOpenAI(
            api_key=os.getenv('AZURE_OPENAI_API_KEY'),
            api_version=os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-01'),
            azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT'),
            model=deployment_name,
            temperature=float(os.getenv('LLM_TEMPERATURE', '1.0'))
        )
    else:
        # Standard OpenAI configuration
        if not os.getenv('OPENAI_API_KEY'):
            logger.warning("  Neither AZURE_OPENAI_API_KEY nor OPENAI_API_KEY is set!")
        return ChatOpenAI(
            api_key=os.getenv('OPENAI_API_KEY'),
            model=os.getenv('LLM_MODEL', 'gpt-4o'),
            temperature=float(os.getenv('LLM_TEMPERATURE', '1.0'))
        )


def extract_json_from_response(response_text: str) -> Dict[str, Any]:
    """Extract JSON object from LLM response."""
    try:
        if '```json' in response_text:
            json_str = response_text.split('```json')[1].split('```')[0]
        elif '{' in response_text:
            start = response_text.index('{')
            end = response_text.rindex('}') + 1
            json_str = response_text[start:end]
        else:
            return {}
        return json.loads(json_str)
    except:
        return {}


def extract_json_array_from_response(response_text: str) -> list:
    """Extract JSON array from LLM response."""
    try:
        if '```json' in response_text:
            json_str = response_text.split('```json')[1].split('```')[0]
        elif '[' in response_text:
            start = response_text.index('[')
            end = response_text.rindex(']') + 1
            json_str = response_text[start:end]
        else:
            return []
        result = json.loads(json_str)
        return result if isinstance(result, list) else [result]
    except:
        return []
