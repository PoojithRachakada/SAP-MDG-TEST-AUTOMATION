"""
Example: Material Master Workflow Testing
Demonstrates how to test SAP MDG material master creation and approval workflow
"""

import pytest
from sap_mdg_automation.automation.workflow_engine import (
    MDGWorkflow,
    ChangeRequest,
    ChangeRequestAction,
    WorkflowStatus
)
from sap_mdg_automation.automation.webdynpro_driver import WebDynproDriver
from sap_mdg_automation.ai.nl_processor import NaturalLanguageTest


class TestMaterialWorkflow:
    """Test cases for material master workflow."""
    
    @pytest.fixture
    def workflow(self):
        """Create workflow instance."""
        return MDGWorkflow("material_master")
    
    @pytest.fixture
    def driver(self):
        """Create WebDynpro driver."""
        driver = WebDynproDriver(
            base_url="https://your-sap-system.com",
            headless=True
        )
        yield driver
        driver.close()
    
    def test_material_creation_happy_path(self, workflow):
        """
        Test successful material creation and approval.
        
        Scenario:
        1. Requestor creates material master
        2. Data steward approves
        3. Material is replicated to ERP
        """
        # Step 1: Create change request as requestor
        workflow.switch_user("requestor")
        cr = workflow.create_change_request(
            entity_type="MAT",
            action=ChangeRequestAction.CREATE
        )
        
        # Set material data
        cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
        cr.set_field("MATERIAL_GENERAL.MATERIAL_DESC", "Test Material 001")
        cr.set_field("MATERIAL_GENERAL.BASE_UNIT", "EA")
        cr.set_field("MATERIAL_GENERAL.MATERIAL_GROUP", "001")
        cr.set_field("MATERIAL_GENERAL.INDUSTRY_SECTOR", "M")
        
        # Submit for approval
        assert workflow.submit_change_request(cr)
        assert cr.status == WorkflowStatus.IN_PROGRESS
        
        # Step 2: Approve as data steward
        workflow.switch_user("data_steward")
        pending = workflow.get_pending_approvals()
        assert len(pending) > 0
        
        assert workflow.approve_change_request(
            cr,
            comment="Material data validated and approved"
        )
        assert cr.status == WorkflowStatus.APPROVED
        
        # Step 3: Verify replication
        assert workflow.is_replicated_to_erp(cr.entity_id)
    
    def test_material_creation_with_rejection(self, workflow):
        """
        Test material creation with rejection scenario.
        
        Scenario:
        1. Requestor creates material with invalid data
        2. Data steward rejects with reason
        3. Requestor corrects and resubmits
        4. Data steward approves
        """
        # Step 1: Create change request with invalid data
        workflow.switch_user("requestor")
        cr = workflow.create_change_request(
            entity_type="MAT",
            action=ChangeRequestAction.CREATE
        )
        
        cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
        cr.set_field("MATERIAL_GENERAL.MATERIAL_DESC", "")  # Invalid: empty
        
        workflow.submit_change_request(cr)
        
        # Step 2: Reject as data steward
        workflow.switch_user("data_steward")
        assert workflow.reject_change_request(
            cr,
            reason="Material description is required"
        )
        assert cr.status == WorkflowStatus.REJECTED
        
        # Step 3: Correct and resubmit
        workflow.switch_user("requestor")
        cr.set_field("MATERIAL_GENERAL.MATERIAL_DESC", "Corrected Material")
        cr.status = WorkflowStatus.PENDING
        workflow.submit_change_request(cr)
        
        # Step 4: Approve
        workflow.switch_user("data_steward")
        assert workflow.approve_change_request(cr)
        assert cr.status == WorkflowStatus.APPROVED
    
    def test_material_modification(self, workflow):
        """
        Test material modification workflow.
        
        Scenario:
        1. Modify existing material
        2. Submit for approval
        3. Approve changes
        """
        workflow.switch_user("requestor")
        
        # Create modification change request
        cr = workflow.create_change_request(
            entity_type="MAT",
            action=ChangeRequestAction.MODIFY
        )
        
        cr.entity_id = "MAT-12345"  # Existing material
        cr.set_field("MATERIAL_GENERAL.MATERIAL_DESC", "Updated Description")
        cr.set_field("MATERIAL_GENERAL.MATERIAL_GROUP", "002")
        
        workflow.submit_change_request(cr)
        
        # Approve
        workflow.switch_user("data_steward")
        assert workflow.approve_change_request(cr)
        assert cr.status == WorkflowStatus.APPROVED
    
    def test_natural_language_material_test(self):
        """
        Test using natural language description.
        
        This demonstrates how business users can write tests in plain English.
        """
        nl_test = NaturalLanguageTest()
        
        test_description = """
        As a requestor:
        1. Create a new material master for product "TEST-MAT-NL-001"
        2. Set material type to "FERT" (Finished Product)
        3. Enter description: "Natural Language Test Material"
        4. Set base unit to "EA" (Each)
        5. Set material group to "001"
        6. Submit change request for approval
        
        As a data steward:
        7. Open the pending change request
        8. Review the material data
        9. Approve the request with comment "Approved via NL test"
        
        Verify:
        - Material is created successfully
        - Workflow status is "Approved"
        - Material is replicated to ERP system
        """
        
        result = nl_test.execute(test_description)
        
        assert result["successful"] > 0
        assert result["failed"] == 0
    
    def test_bulk_material_creation(self, workflow):
        """
        Test bulk material creation.
        
        Scenario:
        1. Create multiple materials in parallel
        2. Bulk approve all
        """
        from sap_mdg_automation.automation.workflow_engine import BulkWorkflow
        
        bulk = BulkWorkflow("material_master")
        
        # Test data for multiple materials
        materials = [
            {
                "entity_type": "MAT",
                "MATERIAL_GENERAL.MATERIAL_TYPE": "FERT",
                "MATERIAL_GENERAL.MATERIAL_DESC": f"Bulk Material {i}",
                "MATERIAL_GENERAL.BASE_UNIT": "EA",
                "MATERIAL_GENERAL.MATERIAL_GROUP": "001"
            }
            for i in range(10)
        ]
        
        # Execute in parallel
        results = bulk.execute_parallel(
            materials,
            max_workers=5,
            user_role="requestor"
        )
        
        # Verify all created
        assert results.success_rate > 0.95
        
        # Bulk approve
        bulk.approve_all(results.change_requests)
        
        # Verify all approved
        for cr in results.change_requests:
            assert cr.status == WorkflowStatus.APPROVED


class TestMaterialWorkflowWithUI:
    """Test cases using WebDynpro UI automation."""
    
    @pytest.fixture
    def driver(self):
        """Create and login to WebDynpro."""
        driver = WebDynproDriver(
            base_url="https://your-sap-system.com",
            headless=False  # Show browser for demo
        )
        
        driver.login(
            username="TEST_USER",
            password="password",
            client="100"
        )
        
        yield driver
        driver.close()
    
    def test_create_material_via_ui(self, driver):
        """
        Test material creation through WebDynpro UI.
        
        This test interacts with the actual SAP UI.
        """
        # Navigate to material master transaction
        driver.navigate_to_transaction("MDG_BS_MAT")
        driver.wait_for_processing()
        
        # Click Create button
        driver.click_button(button_text="Create")
        driver.wait_for_processing()
        
        # Fill material data
        driver.set_input_field("Material Type", "FERT", by_label=True)
        driver.set_input_field("Description", "UI Test Material", by_label=True)
        driver.set_input_field("Base Unit", "EA", by_label=True)
        
        # Select material group from dropdown
        driver.select_dropdown_value("material_group_dd", "001")
        
        # Save
        driver.click_button(button_text="Save")
        driver.wait_for_processing()
        
        # Take screenshot
        driver.take_screenshot("material_created.png")
        
        # Verify success message
        page_title = driver.get_page_title()
        assert "Success" in page_title or "Created" in page_title
    
    def test_approve_material_via_ui(self, driver):
        """Test material approval through UI."""
        # Navigate to approval worklist
        driver.navigate_to_transaction("MDG_BS_MAT_APPR")
        driver.wait_for_processing()
        
        # Get pending approvals table
        approvals = driver.get_table_data("approval_table")
        assert len(approvals) > 0
        
        # Click first approval
        driver.click_table_row("approval_table", 0)
        driver.wait_for_processing()
        
        # Review and approve
        driver.click_button(button_text="Approve")
        driver.wait_for_processing()
        
        # Add comment
        driver.set_input_field("approval_comment", "Approved via automated test")
        driver.click_button(button_text="Confirm")
        driver.wait_for_processing()
        
        # Take screenshot
        driver.take_screenshot("material_approved.png")


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])

# Made with Bob
