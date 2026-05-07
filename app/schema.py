from pydantic import BaseModel
from typing import List, Dict, Any, Optional, Literal

class Task(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    description: str

class Plan(BaseModel):
    tasks: List[Task]
    source: Literal["llm", "fallback"]
    user_intent: str

class ExecutionLog(BaseModel):
    task: str
    tool_name: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class OrchestratorResponse(BaseModel):
    status: str
    logs: List[ExecutionLog]
    reason: Optional[str] = None
    plan_source: Optional[str] = None