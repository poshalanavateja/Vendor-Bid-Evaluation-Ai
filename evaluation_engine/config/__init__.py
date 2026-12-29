"""
Config module for loading centralized configuration files.
"""

import os
import yaml
from pathlib import Path
from functools import lru_cache

CONFIG_DIR = Path(__file__).parent


@lru_cache(maxsize=1)
def load_agent_prompts() -> dict:
    """
    Load all agent prompts from the centralized YAML configuration.
    
    Returns:
        dict: Nested dictionary with prompts organized by agent name
        
    Usage:
        prompts = load_agent_prompts()
        rfp_prompt = prompts['rfp_intelligence']['extraction_prompt']
        compliance_prompt = prompts['compliance']['evaluation_prompt']
    """
    prompts_path = CONFIG_DIR / "agent_prompts.yaml"
    
    if not prompts_path.exists():
        raise FileNotFoundError(f"Agent prompts configuration not found: {prompts_path}")
    
    with open(prompts_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def get_prompt(agent_name: str, prompt_name: str) -> str:
    """
    Get a specific prompt for an agent.
    
    Args:
        agent_name: Name of the agent (e.g., 'rfp_intelligence', 'compliance')
        prompt_name: Name of the prompt (e.g., 'extraction_prompt', 'self_critique_prompt')
        
    Returns:
        str: The prompt text
        
    Raises:
        KeyError: If agent or prompt not found
    """
    prompts = load_agent_prompts()
    
    if agent_name not in prompts:
        raise KeyError(f"Agent '{agent_name}' not found in prompts config. "
                      f"Available agents: {list(prompts.keys())}")
    
    if prompt_name not in prompts[agent_name]:
        raise KeyError(f"Prompt '{prompt_name}' not found for agent '{agent_name}'. "
                      f"Available prompts: {list(prompts[agent_name].keys())}")
    
    return prompts[agent_name][prompt_name]


# Convenience functions for each agent
def get_rfp_intelligence_prompt(prompt_name: str) -> str:
    """Get a prompt for the RFP Intelligence agent."""
    return get_prompt('rfp_intelligence', prompt_name)


def get_compliance_prompt(prompt_name: str) -> str:
    """Get a prompt for the Compliance agent."""
    return get_prompt('compliance', prompt_name)


def get_vendor_intelligence_prompt(prompt_name: str) -> str:
    """Get a prompt for the Vendor Intelligence agent."""
    return get_prompt('vendor_intelligence', prompt_name)


def get_report_generator_prompt(prompt_name: str) -> str:
    """Get a prompt for the Report Generator agent."""
    return get_prompt('report_generator', prompt_name)


def get_orchestrator_prompt(prompt_name: str) -> str:
    """Get a prompt for the Orchestrator agent."""
    return get_prompt('orchestrator', prompt_name)
