from fastapi import FastAPI, HTTPException
from app.core.agent import Planner
from app.core.engine import Orchestrator
from pydantic import BaseModel
from app.schema import OrchestratorResponse
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent-orchestrator")

app = FastAPI()
planner = Planner()

class RequestBody(BaseModel):
    prompt: str

@app.post("/process")
async def process_task(body: RequestBody) -> OrchestratorResponse:
    logger.info(f"Processing request: {body.prompt}")
    
    # 1. Plan
    try:
        plan = await planner.create_plan(body.prompt)
        logger.info(f"Plan created with {len(plan.tasks)} tasks")
    except Exception as e:
        logger.error(f"Planning error: {e}")
        raise HTTPException(status_code=500, detail=f"Planning Error: {e}")

    # 2. Orchestrate
    result = await Orchestrator.run(plan)
    logger.info("Orchestration completed successfully")
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)