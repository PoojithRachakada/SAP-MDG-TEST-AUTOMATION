"""
Unit Tests for Workflow Engine
Tests workflow logic without requiring SAP system connection
"""

import pytest
from datetime import datetime
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.src.automation.workflow_engine import (
    MDGWorkflow,
    ChangeRequest,
    ChangeRequestAction,
    WorkflowStatus,
    BulkWorkflow
)


class TestWorkflowInitialization:
    """Test workflow initialization"""
    
    def test_workflow_creation(self):
        """Test basic workflow creation"""
        workflow = MDGWorkflow("material_master")
        assert workflow.workflow_type == "material_master"
        assert workflow.current_user is None
        assert workflow.current_role is None
        assert len(workflow.steps) == 0
        assert len(workflow.change_requests) == 0
    
    def test_workflow_with_config(self):
        """Test workflow creation with configuration"""
        config = {"timeout": 300, "retry_count": 3}
        workflow = MDGWorkflow("customer_master", config)
        assert workflow.workflow_type == "customer_master"
        assert workflow.config == config


class TestUserManagement:
    """Test user and role management"""
    
    def test_switch_user(self):
        """Test switching user roles"""
        workflow = MDGWorkflow("material_master")
        
        workflow.switch_user("requestor")
        assert workflow.current_role == "requestor"
        assert workflow.current_user == "requestor_user"
        
        workflow.switch_user("data_steward", "custom_user")
        assert workflow.current_role == "data_steward"
        assert workflow.current_user == "custom_user"


class TestChangeRequestCreation:
    """Test change request creation and management"""
    
    def test_create_change_request(self):
        """Test creating a change request"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        
        cr = workflow.create_change_request(
            entity_type="MAT",
            action=ChangeRequestAction.CREATE
        )
        
        assert cr is not None
        assert cr.entity_type == "MAT"
        assert cr.action == ChangeRequestAction.CREATE
        assert cr.status == WorkflowStatus.PENDING
        assert cr.created_by == "requestor_user"
        assert isinstance(cr.created_at, datetime)
    
    def test_create_with_initial_data(self):
        """Test creating change request with initial data"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        
        initial_data = {
            "MATERIAL_TYPE": "FERT",
            "DESCRIPTION": "Test Material"
        }
        
        cr = workflow.create_change_request(
            entity_type="MAT",
            action=ChangeRequestAction.CREATE,
            data=initial_data
        )
        
        assert cr.data == initial_data


class TestFieldOperations:
    """Test field setting and getting operations"""
    
    def test_set_field(self):
        """Test setting field values"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
        cr.set_field("MATERIAL_GENERAL.DESCRIPTION", "Test Material")
        
        assert cr.data["MATERIAL_GENERAL"]["MATERIAL_TYPE"] == "FERT"
        assert cr.data["MATERIAL_GENERAL"]["DESCRIPTION"] == "Test Material"
    
    def test_get_field(self):
        """Test getting field values"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
        
        value = cr.get_field("MATERIAL_GENERAL.MATERIAL_TYPE")
        assert value == "FERT"
        
        # Test non-existent field
        value = cr.get_field("NON_EXISTENT.FIELD")
        assert value is None
    
    def test_nested_field_creation(self):
        """Test automatic nested structure creation"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        cr.set_field("LEVEL1.LEVEL2.LEVEL3", "deep_value")
        
        assert cr.data["LEVEL1"]["LEVEL2"]["LEVEL3"] == "deep_value"


class TestWorkflowSubmission:
    """Test change request submission"""
    
    def test_submit_change_request(self):
        """Test submitting a change request"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        result = workflow.submit_change_request(cr)
        
        assert result is True
        assert cr.status == WorkflowStatus.IN_PROGRESS
    
    def test_submit_non_pending_request(self):
        """Test submitting a non-pending request fails"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        cr.status = WorkflowStatus.APPROVED
        result = workflow.submit_change_request(cr)
        
        assert result is False


class TestApprovalWorkflow:
    """Test approval and rejection workflows"""
    
    def test_approve_change_request(self):
        """Test approving a change request"""
        workflow = MDGWorkflow("material_master")
        
        # Create and submit as requestor
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        workflow.submit_change_request(cr)
        
        # Approve as data steward
        workflow.switch_user("data_steward")
        result = workflow.approve_change_request(cr, "Looks good!")
        
        assert result is True
        assert cr.status == WorkflowStatus.APPROVED
        assert cr.approved_by == "data_steward_user"
        assert cr.approved_at is not None
        assert "Looks good!" in cr.comments[0]
    
    def test_reject_change_request(self):
        """Test rejecting a change request"""
        workflow = MDGWorkflow("material_master")
        
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        workflow.submit_change_request(cr)
        
        workflow.switch_user("data_steward")
        result = workflow.reject_change_request(cr, "Invalid data")
        
        assert result is True
        assert cr.status == WorkflowStatus.REJECTED
        assert "REJECTED: Invalid data" in cr.comments[0]
    
    def test_approve_pending_request_fails(self):
        """Test approving a pending request fails"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        workflow.switch_user("data_steward")
        result = workflow.approve_change_request(cr)
        
        assert result is False


class TestPendingApprovals:
    """Test getting pending approvals"""
    
    def test_get_pending_approvals(self):
        """Test retrieving pending approvals"""
        workflow = MDGWorkflow("material_master")
        
        # Create multiple change requests
        workflow.switch_user("requestor")
        cr1 = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        cr2 = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        cr3 = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        # Submit two
        workflow.submit_change_request(cr1)
        workflow.submit_change_request(cr2)
        
        # Get pending approvals
        workflow.switch_user("data_steward")
        pending = workflow.get_pending_approvals()
        
        assert len(pending) == 2
        assert cr1 in pending
        assert cr2 in pending
        assert cr3 not in pending


class TestComments:
    """Test comment functionality"""
    
    def test_add_comment(self):
        """Test adding comments to change request"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        cr.add_comment("First comment", "user1")
        cr.add_comment("Second comment", "user2")
        
        assert len(cr.comments) == 2
        assert "[user1] First comment" in cr.comments[0]
        assert "[user2] Second comment" in cr.comments[1]


class TestBulkWorkflow:
    """Test bulk workflow operations"""
    
    def test_bulk_workflow_creation(self):
        """Test creating bulk workflow"""
        bulk = BulkWorkflow("material_master")
        assert bulk.workflow_type == "material_master"
        assert len(bulk.workflows) == 0
    
    def test_bulk_execution(self):
        """Test bulk workflow execution"""
        bulk = BulkWorkflow("material_master")
        
        data_list = [
            {"entity_type": "MAT", "MATERIAL_TYPE": "FERT"},
            {"entity_type": "MAT", "MATERIAL_TYPE": "HALB"},
            {"entity_type": "MAT", "MATERIAL_TYPE": "ROH"}
        ]
        
        results = bulk.execute_parallel(data_list, max_workers=2, user_role="requestor")
        
        assert results.success_rate > 0
        assert len(results.change_requests) == 3


class TestWorkflowStatus:
    """Test workflow status tracking"""
    
    def test_get_workflow_status(self):
        """Test getting workflow status"""
        workflow = MDGWorkflow("material_master")
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        
        status = workflow.get_workflow_status(cr)
        
        assert status["entity_type"] == "MAT"
        assert status["action"] == "create"
        assert status["status"] == "pending"
        assert status["created_by"] == "requestor_user"


class TestCompleteWorkflow:
    """Test complete end-to-end workflows"""
    
    def test_material_creation_workflow(self):
        """Test complete material creation workflow"""
        workflow = MDGWorkflow("material_master")
        
        # Step 1: Create as requestor
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
        cr.set_field("MATERIAL_GENERAL.DESCRIPTION", "Test Material")
        
        # Step 2: Submit
        assert workflow.submit_change_request(cr)
        assert cr.status == WorkflowStatus.IN_PROGRESS
        
        # Step 3: Approve
        workflow.switch_user("data_steward")
        assert workflow.approve_change_request(cr, "Approved")
        assert cr.status == WorkflowStatus.APPROVED
    
    def test_rejection_and_resubmit_workflow(self):
        """Test rejection and resubmission workflow"""
        workflow = MDGWorkflow("material_master")
        
        # Create and submit
        workflow.switch_user("requestor")
        cr = workflow.create_change_request("MAT", ChangeRequestAction.CREATE)
        workflow.submit_change_request(cr)
        
        # Reject
        workflow.switch_user("data_steward")
        workflow.reject_change_request(cr, "Missing data")
        assert cr.status == WorkflowStatus.REJECTED
        
        # Correct and resubmit
        workflow.switch_user("requestor")
        cr.set_field("MATERIAL_GENERAL.DESCRIPTION", "Corrected")
        cr.status = WorkflowStatus.PENDING
        workflow.submit_change_request(cr)
        
        # Approve
        workflow.switch_user("data_steward")
        workflow.approve_change_request(cr)
        assert cr.status == WorkflowStatus.APPROVED


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])

# Made with Bob
