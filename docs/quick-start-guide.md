# SAP MDG Test Automation - Quick Start Guide

## Overview

This guide will help you get started with SAP MDG WebDynpro workflow test automation in under 30 minutes.

## Prerequisites

Before you begin, ensure you have:

- Python 3.11 or higher installed
- Node.js 18 or higher installed
- Access to an SAP MDG system
- Chrome or Firefox browser
- Basic understanding of SAP MDG workflows

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd sap-mdg-test-automation
```

### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
# Navigate to frontend directory
cd ../frontend

# Install dependencies
npm install
```

### 4. Configuration

Create your SAP configuration file:

```bash
cd ../backend
cp config/sap_config.example.yaml config/sap_config.yaml
```

Edit `config/sap_config.yaml`:

```yaml
sap:
  url: "https://your-sap-system.com:port"
  client: "100"
  language: "EN"

users:
  requestor:
    username: "YOUR_REQUESTOR_USER"
    password: "${SAP_REQUESTOR_PASSWORD}"  # Use environment variable
  approver:
    username: "YOUR_APPROVER_USER"
    password: "${SAP_APPROVER_PASSWORD}"
  data_steward:
    username: "YOUR_STEWARD_USER"
    password: "${SAP_STEWARD_PASSWORD}"

workflows:
  material_master:
    transaction: "MDG_BS_MAT"
    change_request_type: "MAT_CR"
  customer_master:
    transaction: "MDG_BS_BP"
    change_request_type: "BP_CR"
```

### 5. Set Environment Variables

Create a `.env` file in the backend directory:

```bash
# SAP Credentials (never commit these!)
SAP_REQUESTOR_PASSWORD=your_password_here
SAP_APPROVER_PASSWORD=your_password_here
SAP_STEWARD_PASSWORD=your_password_here

# OpenAI API Key (for AI features)
OPENAI_API_KEY=your_openai_key_here

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/sap_mdg_tests

# Redis
REDIS_URL=redis://localhost:6379
```

## Your First Test

### Option 1: Natural Language Test (Easiest)

Create a file `my_first_test.py`:

```python
from sap_mdg_automation.ai.nl_processor import NaturalLanguageTest

# Initialize
nl_test = NaturalLanguageTest()

# Write test in plain English
test_description = """
As a requestor:
1. Create a new material master for product "TEST-001"
2. Set material type to "FERT"
3. Enter description: "My First Test Material"
4. Set base unit to "EA"
5. Submit for approval

As an approver:
6. Open the pending change request
7. Approve with comment "Looks good!"

Verify:
- Material is created
- Status is "Approved"
"""

# Execute
result = nl_test.execute(test_description)
print(f"Test completed: {result['successful']} passed, {result['failed']} failed")
```

Run it:

```bash
python my_first_test.py
```

### Option 2: Programmatic Test

Create `test_material.py`:

```python
from sap_mdg_automation.automation.workflow_engine import (
    MDGWorkflow,
    ChangeRequestAction
)

# Initialize workflow
workflow = MDGWorkflow("material_master")

# Step 1: Create as requestor
workflow.switch_user("requestor")
cr = workflow.create_change_request(
    entity_type="MAT",
    action=ChangeRequestAction.CREATE
)

# Set data
cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
cr.set_field("MATERIAL_GENERAL.MATERIAL_DESC", "Test Material")
cr.set_field("MATERIAL_GENERAL.BASE_UNIT", "EA")

# Submit
workflow.submit_change_request(cr)
print(f"Change request created: {cr.id}")

# Step 2: Approve as data steward
workflow.switch_user("data_steward")
workflow.approve_change_request(cr, "Approved!")
print(f"Status: {cr.status.value}")
```

### Option 3: UI Automation Test

Create `test_ui.py`:

```python
from sap_mdg_automation.automation.webdynpro_driver import WebDynproDriver

# Initialize driver
with WebDynproDriver("https://your-sap-system.com") as driver:
    # Login
    driver.login(
        username="YOUR_USER",
        password="YOUR_PASSWORD",
        client="100"
    )
    
    # Navigate to transaction
    driver.navigate_to_transaction("MDG_BS_MAT")
    
    # Click Create
    driver.click_button(button_text="Create")
    
    # Fill form
    driver.set_input_field("Material Type", "FERT", by_label=True)
    driver.set_input_field("Description", "UI Test", by_label=True)
    
    # Save
    driver.click_button(button_text="Save")
    
    # Take screenshot
    driver.take_screenshot("result.png")
    
    print("Test completed!")
```

## Running Tests with pytest

Create `tests/test_workflows.py`:

```python
import pytest
from sap_mdg_automation.automation.workflow_engine import MDGWorkflow

class TestMaterialWorkflow:
    @pytest.fixture
    def workflow(self):
        return MDGWorkflow("material_master")
    
    def test_create_material(self, workflow):
        workflow.switch_user("requestor")
        cr = workflow.create_change_request(
            entity_type="MAT",
            action="CREATE"
        )
        assert cr is not None
```

Run tests:

```bash
pytest tests/ -v
```

## Viewing Reports

### Start the Dashboard

```bash
# Terminal 1: Start backend API
cd backend
uvicorn src.api.routes:app --reload

# Terminal 2: Start frontend
cd frontend
npm start
```

Open browser: `http://localhost:3000`

### Generate Report

```python
from sap_mdg_automation.reporting.dashboard import TestDashboard

dashboard = TestDashboard()
# ... add test results ...

# Export report
html_report = dashboard.export_report(format="html")
with open("report.html", "w") as f:
    f.write(html_report)
```

## Common Workflows

### Material Master Creation

```python
workflow = MDGWorkflow("material_master")
workflow.switch_user("requestor")

cr = workflow.create_change_request(
    entity_type="MAT",
    action=ChangeRequestAction.CREATE
)

cr.set_field("MATERIAL_GENERAL.MATERIAL_TYPE", "FERT")
cr.set_field("MATERIAL_GENERAL.MATERIAL_DESC", "Product Name")
cr.set_field("MATERIAL_GENERAL.BASE_UNIT", "EA")
cr.set_field("MATERIAL_GENERAL.MATERIAL_GROUP", "001")

workflow.submit_change_request(cr)

workflow.switch_user("data_steward")
workflow.approve_change_request(cr)
```

### Customer Master Creation

```python
workflow = MDGWorkflow("customer_master")
workflow.switch_user("requestor")

cr = workflow.create_change_request(
    entity_type="BP",
    action=ChangeRequestAction.CREATE
)

cr.set_field("BP_HEADER.NAME", "Customer Inc.")
cr.set_field("BP_HEADER.COUNTRY", "US")
cr.set_field("BP_ADDRESS.CITY", "New York")
cr.set_field("BP_ADDRESS.POSTAL_CODE", "10001")

workflow.submit_change_request(cr)
```

### Bulk Operations

```python
from sap_mdg_automation.automation.workflow_engine import BulkWorkflow

bulk = BulkWorkflow("material_master")

# Load from Excel
materials = bulk.load_from_excel("test_data/materials.xlsx")

# Execute in parallel
results = bulk.execute_parallel(
    materials,
    max_workers=5,
    user_role="requestor"
)

# Bulk approve
bulk.approve_all(results.change_requests)

print(f"Success rate: {results.success_rate * 100}%")
```

## Tips & Best Practices

### 1. Use Natural Language for Business Users

Natural language tests are perfect for business analysts who understand workflows but not coding:

```python
test = """
Create material TEST-001 as FERT
Set description to "Test Product"
Submit and approve
Verify material exists in ERP
"""
```

### 2. Use Programmatic Tests for Complex Logic

For complex scenarios with conditionals and loops, use Python:

```python
for i in range(100):
    cr = workflow.create_change_request(...)
    if i % 2 == 0:
        workflow.approve_change_request(cr)
    else:
        workflow.reject_change_request(cr, "Test rejection")
```

### 3. Organize Tests by Workflow Type

```
tests/
├── material_master/
│   ├── test_creation.py
│   ├── test_modification.py
│   └── test_deletion.py
├── customer_master/
│   ├── test_creation.py
│   └── test_approval.py
└── vendor_master/
    └── test_workflows.py
```

### 4. Use Fixtures for Common Setup

```python
@pytest.fixture
def authenticated_workflow():
    workflow = MDGWorkflow("material_master")
    workflow.switch_user("requestor")
    return workflow
```

### 5. Take Screenshots on Failure

```python
try:
    driver.click_button("Save")
except Exception as e:
    driver.take_screenshot(f"error_{datetime.now()}.png")
    raise
```

## Troubleshooting

### Issue: Cannot connect to SAP

**Solution:** Check your SAP URL, credentials, and network connectivity.

```python
# Test connection
driver = WebDynproDriver("https://your-sap-system.com")
driver.login("user", "pass", "100")
print(driver.get_page_title())  # Should show SAP page
```

### Issue: Element not found

**Solution:** Use wait strategies and verify element IDs.

```python
driver.wait_for_processing()  # Wait for page to load
element = driver.find_element_by_label("Material Type")
```

### Issue: Tests are slow

**Solution:** Use parallel execution and headless mode.

```python
# Headless mode
driver = WebDynproDriver(url, headless=True)

# Parallel execution
bulk.execute_parallel(data, max_workers=10)
```

## Next Steps

1. **Read the User Guide**: `docs/user-guide.md`
2. **Explore Examples**: `examples/` directory
3. **Check API Reference**: `docs/api-reference.md`
4. **Join Community**: [Link to community forum]
5. **Watch Tutorials**: [Link to video tutorials]

## Getting Help

- **Documentation**: `docs/` directory
- **Examples**: `examples/` directory
- **Issues**: [GitHub Issues]
- **Email**: support@example.com

## What's Next?

Now that you've completed your first test, explore:

- **Advanced Features**: AI-powered test generation, self-healing tests
- **Integration**: CI/CD pipeline integration
- **Reporting**: Advanced analytics and dashboards
- **Performance Testing**: Load testing for workflows

Happy Testing! 🚀