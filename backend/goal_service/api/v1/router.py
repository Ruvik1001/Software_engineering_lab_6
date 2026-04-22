"""Goal service HTTP API routes."""

from fastapi import APIRouter, Depends

from schema.goal import CreateGoalRequest, GoalResponse
from use_case.service import GoalService
from util.dependencies import get_goal_service, get_owner_id

goal_router = APIRouter(tags=["goals"])


@goal_router.post(
    "/goals",
    response_model=GoalResponse,
    summary="Create goal",
    description="Creates a planning goal for an executor.",
)
def create(
    req: CreateGoalRequest,
    owner_id: int = Depends(get_owner_id),
    service: GoalService = Depends(get_goal_service),
) -> GoalResponse:
    """Create a goal for the current owner."""
    return GoalResponse.model_validate(service.create_goal(title=req.title, owner_id=owner_id))


@goal_router.get(
    "/goals",
    response_model=list[GoalResponse],
    summary="List goals",
    description="Returns all goals for the current owner from PostgreSQL.",
)
def list_all(
    owner_id: int = Depends(get_owner_id),
    service: GoalService = Depends(get_goal_service),
) -> list[GoalResponse]:
    """List all goals for the current owner."""
    return [GoalResponse.model_validate(item) for item in service.list_goals(owner_id)]
