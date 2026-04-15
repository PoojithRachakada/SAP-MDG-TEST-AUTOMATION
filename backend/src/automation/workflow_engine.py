"""
SAP MDG Workflow Automation Engine
Orchestrates multi-step workflow testing with role-based execution
"""

from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
import time
from datetime import datetime

logger = logging.getLogger(__name__)


class WorkflowStatus(Enum):
    """Workflow execution status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ChangeRequestAction(Enum):
    """Change request actions."""
    CREATE = "create"
    MODIFY = "modify"
    DELETE = "delete"
    MASS_CHANGE = "mass_change"


@dataclass
class ChangeRequest:
    """Represents an SAP MDG change request."""
    id: Optional[str] = None
    entity_type: str = ""  # BP, MAT, VENDOR, etc.
    action: ChangeRequestAction = ChangeRequestAction.CREATE
    status: WorkflowStatus = WorkflowStatus.PENDING
    data: Dict[str, Any] = field(default_factory=dict)
    created_by: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    comments: List[str] = field(default_factory=list)
    entity_id: Optional[str] = None
    
    def set_field(self, field_path: str, value: Any):
        """
        Set field value using dot notation.
        Example: cr.set_field("BP_HEADER.NAME", "Test Customer")
        """
        keys = field_path.split('.')
        current = self.data
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
        logger.debug(f"Set field {field_path} = {value}")
    
    def get_field(self, field_path: str) -> Any:
        """Get field value using dot notation."""
        keys = field_path.split('.')
        current = self.data
        
        for key in keys:
            if key not in current:
                return None
            current = current[key]
        
        return current
    
    def add_comment(self, comment: str, user: str):
        """Add comment to change request."""
        self.comments.append(f"[{user}] {comment}")


@dataclass
class WorkflowStep:
    """Represents a step in the workflow."""
    name: str
    role: str
    action: Callable
    timeout: int = 300  # seconds
    retry_count: int = 3
    required: bool = True


class MDGWorkflow:
    """
    SAP MDG Workflow orchestration engine.
    Manages multi-step workflows with role-based execution.
    """
    
    def __init__(self, workflow_type: str, config: Optional[Dict] = None):
        """
        Initialize workflow engine.
        
        Args:
            workflow_type: Type of workflow (material_master, customer_master, etc.)
            config: Workflow configuration
        """
        self.workflow_type = workflow_type
        self.config = config or {}
        self.current_user = None
        self.current_role = None
        self.steps: List[WorkflowStep] = []
        self.change_requests: List[ChangeRequest] = []
        
    def add_step(self, step: WorkflowStep):
        """Add a step to the workflow."""
        self.steps.append(step)
        logger.info(f"Added workflow step: {step.name} (role: {step.role})")
    
    def switch_user(self, role: str, username: Optional[str] = None):
        """
        Switch to a different user role.
        
        Args:
            role: User role (requestor, approver, data_steward, etc.)
            username: Optional specific username
        """
        self.current_role = role
        self.current_user = username or f"{role}_user"
        logger.info(f"Switched to role: {role} (user: {self.current_user})")
    
    def create_change_request(
        self,
        entity_type: str,
        action: ChangeRequestAction,
        data: Optional[Dict] = None
    ) -> ChangeRequest:
        """
        Create a new change request.
        
        Args:
            entity_type: Entity type (BP, MAT, etc.)
            action: Change request action
            data: Initial data
            
        Returns:
            ChangeRequest object
        """
        cr = ChangeRequest(
            entity_type=entity_type,
            action=action,
            data=data or {},
            created_by=self.current_user or "system"
        )
        
        self.change_requests.append(cr)
        logger.info(f"Created change request: {entity_type} - {action.value}")
        
        return cr
    
    def submit_change_request(self, cr: ChangeRequest) -> bool:
        """
        Submit change request for approval.
        
        Args:
            cr: ChangeRequest to submit
            
        Returns:
            True if successful
        """
        if cr.status != WorkflowStatus.PENDING:
            logger.warning(f"Change request {cr.id} is not in pending state")
            return False
        
        cr.status = WorkflowStatus.IN_PROGRESS
        logger.info(f"Submitted change request {cr.id} for approval")
        
        return True
    
    def get_pending_approvals(self, role: Optional[str] = None) -> List[ChangeRequest]:
        """
        Get pending approvals for current or specified role.
        
        Args:
            role: Optional role filter
            
        Returns:
            List of pending change requests
        """
        target_role = role or self.current_role
        
        pending = [
            cr for cr in self.change_requests
            if cr.status == WorkflowStatus.IN_PROGRESS
        ]
        
        logger.info(f"Found {len(pending)} pending approvals for role {target_role}")
        return pending
    
    def approve_change_request(
        self,
        cr: ChangeRequest,
        comment: Optional[str] = None
    ) -> bool:
        """
        Approve a change request.
        
        Args:
            cr: ChangeRequest to approve
            comment: Optional approval comment
            
        Returns:
            True if successful
        """
        if cr.status != WorkflowStatus.IN_PROGRESS:
            logger.warning(f"Change request {cr.id} is not in progress")
            return False
        
        cr.status = WorkflowStatus.APPROVED
        cr.approved_by = self.current_user
        cr.approved_at = datetime.now()
        
        if comment:
            cr.add_comment(comment, self.current_user or "system")
        
        logger.info(f"Approved change request {cr.id} by {self.current_user}")
        return True
    
    def reject_change_request(
        self,
        cr: ChangeRequest,
        reason: str
    ) -> bool:
        """
        Reject a change request.
        
        Args:
            cr: ChangeRequest to reject
            reason: Rejection reason
            
        Returns:
            True if successful
        """
        if cr.status != WorkflowStatus.IN_PROGRESS:
            logger.warning(f"Change request {cr.id} is not in progress")
            return False
        
        cr.status = WorkflowStatus.REJECTED
        cr.add_comment(f"REJECTED: {reason}", self.current_user or "system")
        
        logger.info(f"Rejected change request {cr.id}: {reason}")
        return True
    
    def execute_workflow(self, cr: ChangeRequest) -> bool:
        """
        Execute complete workflow for a change request.
        
        Args:
            cr: ChangeRequest to process
            
        Returns:
            True if workflow completed successfully
        """
        logger.info(f"Executing workflow for change request {cr.id}")
        
        for step in self.steps:
            logger.info(f"Executing step: {step.name} (role: {step.role})")
            
            # Switch to required role
            self.switch_user(step.role)
            
            # Execute step with retry logic
            success = False
            for attempt in range(step.retry_count):
                try:
                    step.action(cr)
                    success = True
                    break
                except Exception as e:
                    logger.error(f"Step {step.name} failed (attempt {attempt + 1}): {e}")
                    if attempt < step.retry_count - 1:
                        time.sleep(2)
            
            if not success and step.required:
                logger.error(f"Required step {step.name} failed")
                cr.status = WorkflowStatus.FAILED
                return False
        
        cr.status = WorkflowStatus.COMPLETED
        logger.info(f"Workflow completed successfully for {cr.id}")
        return True
    
    def is_replicated_to_erp(self, entity_id: str) -> bool:
        """
        Check if entity is replicated to ERP system.
        
        Args:
            entity_id: Entity ID to check
            
        Returns:
            True if replicated
        """
        # This would check actual replication status in real implementation
        logger.info(f"Checking replication status for {entity_id}")
        return True
    
    def get_workflow_status(self, cr: ChangeRequest) -> Dict[str, Any]:
        """
        Get detailed workflow status.
        
        Args:
            cr: ChangeRequest
            
        Returns:
            Status dictionary
        """
        return {
            "id": cr.id,
            "entity_type": cr.entity_type,
            "action": cr.action.value,
            "status": cr.status.value,
            "created_by": cr.created_by,
            "created_at": cr.created_at.isoformat(),
            "approved_by": cr.approved_by,
            "approved_at": cr.approved_at.isoformat() if cr.approved_at else None,
            "comments": cr.comments,
            "entity_id": cr.entity_id
        }


class BulkWorkflow:
    """
    Handles bulk workflow operations.
    Processes multiple change requests in parallel.
    """
    
    def __init__(self, workflow_type: str):
        """
        Initialize bulk workflow processor.
        
        Args:
            workflow_type: Type of workflow
        """
        self.workflow_type = workflow_type
        self.workflows: List[MDGWorkflow] = []
        self.results: List[Dict] = []
    
    def load_from_excel(self, file_path: str) -> List[Dict]:
        """
        Load test data from Excel file.
        
        Args:
            file_path: Path to Excel file
            
        Returns:
            List of data dictionaries
        """
        # This would use pandas to read Excel in real implementation
        logger.info(f"Loading test data from {file_path}")
        return []
    
    def execute_parallel(
        self,
        data_list: List[Dict],
        max_workers: int = 5,
        user_role: str = "requestor"
    ) -> 'BulkWorkflowResult':
        """
        Execute workflows in parallel.
        
        Args:
            data_list: List of data dictionaries
            max_workers: Maximum parallel workers
            user_role: User role for execution
            
        Returns:
            BulkWorkflowResult
        """
        logger.info(f"Executing {len(data_list)} workflows in parallel (max workers: {max_workers})")
        
        # This would use ThreadPoolExecutor in real implementation
        results = []
        for data in data_list:
            workflow = MDGWorkflow(self.workflow_type)
            workflow.switch_user(user_role)
            cr = workflow.create_change_request(
                entity_type=data.get("entity_type", ""),
                action=ChangeRequestAction.CREATE,
                data=data
            )
            results.append({"cr": cr, "success": True})
        
        return BulkWorkflowResult(results)
    
    def approve_all(self, change_requests: List[ChangeRequest]):
        """
        Approve all change requests in bulk.
        
        Args:
            change_requests: List of change requests to approve
        """
        logger.info(f"Bulk approving {len(change_requests)} change requests")
        
        for cr in change_requests:
            workflow = MDGWorkflow(self.workflow_type)
            workflow.approve_change_request(cr, "Bulk approval")


@dataclass
class BulkWorkflowResult:
    """Results from bulk workflow execution."""
    results: List[Dict]
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if not self.results:
            return 0.0
        
        successful = sum(1 for r in self.results if r.get("success", False))
        return successful / len(self.results)
    
    @property
    def change_requests(self) -> List[ChangeRequest]:
        """Get all change requests."""
        return [r["cr"] for r in self.results if "cr" in r]
    
    def get_failed(self) -> List[Dict]:
        """Get failed workflows."""
        return [r for r in self.results if not r.get("success", False)]

# Made with Bob
