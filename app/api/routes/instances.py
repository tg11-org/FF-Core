"""
Instance management routes.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User
from app.schemas.instances import (
    InstanceCreateRequest,
    InstanceCreateResponse,
    InstanceResponse,
    JobResponse,
)
from app.schemas.common import PaginatedResponse
from app.services.instances import instance_service
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/instances", tags=["instances"])


@router.post("", response_model=InstanceCreateResponse, status_code=status.HTTP_201_CREATED)
def create_instance(
    request: InstanceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InstanceCreateResponse:
    """
    Create a new instance.

    Validates plan exists, selects node, creates instance and provision job.

    Args:
        request: Instance creation request
        current_user: Authenticated user
        db: Database session (injected)

    Returns:
        Created instance and associated job

    Raises:
        HTTPException: If validation fails or no suitable node available.
    """
    try:
        instance, job = instance_service.create_instance(
            db=db,
            account_id=current_user.account_id,
            plan_id=request.plan_id,
            hostname=request.hostname,
        )

        return InstanceCreateResponse(
            instance=instance,  # type: ignore
            job=job,  # type: ignore
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create instance",
        )


@router.get("", response_model=PaginatedResponse)
def list_instances(
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    """
    List instances for authenticated account.

    Args:
        current_user: Authenticated user
        skip: Number of records to skip (pagination)
        limit: Maximum records to return
        db: Database session (injected)

    Returns:
        Paginated list of instances
    """
    try:
        instances, total = instance_service.list_instances(
            db=db,
            account_id=current_user.account_id,
            skip=skip,
            limit=limit,
        )

        return PaginatedResponse(
            items=[InstanceResponse.from_orm(i) for i in instances],  # type: ignore
            total=total,
            offset=skip,
            limit=limit,
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list instances",
        )


@router.get("/{instance_id}", response_model=InstanceResponse)
def get_instance(
    instance_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InstanceResponse:
    """
    Get a single instance by ID.

    Args:
        instance_id: Instance ID
        current_user: Authenticated user
        db: Database session (injected)

    Returns:
        Instance details

    Raises:
        HTTPException: If instance not found or not owned by account
    """
    try:
        instance = instance_service.get_instance(
            db=db,
            account_id=current_user.account_id,
            instance_id=instance_id,
        )

        if not instance:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Instance not found",
            )

        return InstanceResponse.from_orm(instance)  # type: ignore

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get instance",
        )


@router.delete("/{instance_id}", response_model=JobResponse)
def delete_instance(
    instance_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobResponse:
    """
    Delete an instance (enqueue deletion job).

    Args:
        instance_id: Instance ID
        current_user: Authenticated user
        db: Database session (injected)

    Returns:
        Created deletion job

    Raises:
        HTTPException: If instance not found or not owned by account
    """
    try:
        job = instance_service.delete_instance(
            db=db,
            account_id=current_user.account_id,
            instance_id=instance_id,
        )

        return JobResponse.from_orm(job)  # type: ignore

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete instance",
        )


@router.post("/{instance_id}/start", response_model=JobResponse)
def start_instance(
    instance_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobResponse:
    """
    Start a stopped instance.

    Args:
        instance_id: Instance ID
        current_user: Authenticated user
        db: Database session (injected)

    Returns:
        Created start job

    Raises:
        HTTPException: If instance not found or not owned by account
    """
    try:
        job = instance_service.start_instance(
            db=db,
            account_id=current_user.account_id,
            instance_id=instance_id,
        )

        return JobResponse.from_orm(job)  # type: ignore

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start instance",
        )


@router.post("/{instance_id}/stop", response_model=JobResponse)
def stop_instance(
    instance_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobResponse:
    """
    Stop a running instance.

    Args:
        instance_id: Instance ID
        current_user: Authenticated user
        db: Database session (injected)

    Returns:
        Created stop job

    Raises:
        HTTPException: If instance not found or not owned by account
    """
    try:
        job = instance_service.stop_instance(
            db=db,
            account_id=current_user.account_id,
            instance_id=instance_id,
        )

        return JobResponse.from_orm(job)  # type: ignore

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to stop instance",
        )


@router.post("/{instance_id}/reboot", response_model=JobResponse)
def reboot_instance(
    instance_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobResponse:
    """
    Reboot a running instance.

    Args:
        instance_id: Instance ID
        current_user: Authenticated user
        db: Database session (injected)

    Returns:
        Created reboot job

    Raises:
        HTTPException: If instance not found or not owned by account
    """
    try:
        job = instance_service.reboot_instance(
            db=db,
            account_id=current_user.account_id,
            instance_id=instance_id,
        )

        return JobResponse.from_orm(job)  # type: ignore

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reboot instance",
        )
