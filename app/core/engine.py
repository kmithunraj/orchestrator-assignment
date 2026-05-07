from app.core.tools import TOOL_REGISTRY
from app.schema import OrchestratorResponse, ExecutionLog, Plan
import logging

logger = logging.getLogger("agent-orchestrator")

class Orchestrator:
    @staticmethod
    async def run(plan: Plan) -> OrchestratorResponse:
        logs = []
        cancellation_succeeded = False

        if not plan.tasks:
            return OrchestratorResponse(
                status="failed",
                reason="No executable tasks were produced from the request.",
                logs=[],
                plan_source=plan.source,
            )

        for task in plan.tasks:
            logger.info(f"Executing task: {task.tool_name} with args: {task.arguments}")
            tool = TOOL_REGISTRY.get(task.tool_name)

            if not tool:
                logger.error(f"Tool not found: {task.tool_name}")
                logs.append(ExecutionLog(task=task.description, tool_name=task.tool_name, error="Tool not found"))
                return OrchestratorResponse(
                    status="failed",
                    reason=f"Unknown tool requested: {task.tool_name}",
                    logs=logs,
                    plan_source=plan.source,
                )

            if task.tool_name == "send_email" and not cancellation_succeeded:
                logs.append(
                    ExecutionLog(
                        task=task.description,
                        tool_name=task.tool_name,
                        error="Blocked by guardrail: cannot send confirmation before successful cancellation.",
                    )
                )
                return OrchestratorResponse(
                    status="failed",
                    reason="Guardrail blocked send_email because cancellation did not succeed first.",
                    logs=logs,
                    plan_source=plan.source,
                )

            try:
                # Execute the mock tool
                result = await tool(**task.arguments)
                logger.info(f"Task {task.tool_name} completed successfully")
                logs.append(ExecutionLog(task=task.description, tool_name=task.tool_name, result=result))

                # Guardrail: Stop if a tool reports a logical error
                if result.get("status") == "error":
                    logger.error(f"Task {task.tool_name} failed: {result}")
                    return OrchestratorResponse(
                        status="failed",
                        reason=f"Step failed: {task.description}",
                        logs=logs,
                        plan_source=plan.source,
                    )
                if task.tool_name == "cancel_order":
                    cancellation_succeeded = True

            except Exception as e:
                logger.error(f"Task {task.tool_name} crashed: {e}")
                logs.append(ExecutionLog(task=task.description, tool_name=task.tool_name, error=str(e)))
                return OrchestratorResponse(
                    status="error",
                    reason="System crash",
                    logs=logs,
                    plan_source=plan.source,
                )

        return OrchestratorResponse(status="completed", logs=logs, plan_source=plan.source)