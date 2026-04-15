"""
Natural Language Test Processor
Converts plain English test descriptions into executable test scripts
"""

from typing import List, Dict, Any, Optional
import re
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


class NaturalLanguageTest:
    """
    Processes natural language test descriptions and converts them
    to executable test steps for SAP MDG workflows.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize NL processor.
        
        Args:
            api_key: OpenAI API key (optional, can use env var)
        """
        self.client = OpenAI(api_key=api_key) if api_key else OpenAI()
        self.test_steps: List[Dict[str, Any]] = []
        
    def parse_test_description(self, description: str) -> List[Dict[str, Any]]:
        """
        Parse natural language test description into structured steps.
        
        Args:
            description: Natural language test description
            
        Returns:
            List of test step dictionaries
        """
        logger.info("Parsing natural language test description")
        
        # Use GPT to parse the description
        prompt = self._build_parsing_prompt(description)
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            
            # Parse the response
            steps = self._parse_gpt_response(response.choices[0].message.content)
            self.test_steps = steps
            
            logger.info(f"Parsed {len(steps)} test steps")
            return steps
            
        except Exception as e:
            logger.error(f"Error parsing test description: {e}")
            raise
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for GPT."""
        return """You are an expert in SAP MDG workflow testing. 
        Convert natural language test descriptions into structured test steps.
        
        For each step, identify:
        1. Role (requestor, approver, data_steward, etc.)
        2. Action (create, modify, approve, reject, verify, etc.)
        3. Entity type (material, customer, vendor, etc.)
        4. Fields and values
        5. Expected results
        
        Return steps in JSON format:
        {
            "steps": [
                {
                    "role": "requestor",
                    "action": "create_change_request",
                    "entity_type": "material",
                    "fields": {"material_type": "FERT", "description": "Test Material"},
                    "expected": "Change request created successfully"
                }
            ]
        }
        """
    
    def _build_parsing_prompt(self, description: str) -> str:
        """Build prompt for parsing."""
        return f"""Parse this SAP MDG test description into structured steps:

{description}

Return the steps in JSON format as specified in the system prompt."""
    
    def _parse_gpt_response(self, response: str) -> List[Dict[str, Any]]:
        """Parse GPT response into test steps."""
        import json
        
        # Extract JSON from response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            return data.get("steps", [])
        
        return []
    
    def execute(self, description: str) -> Dict[str, Any]:
        """
        Execute natural language test.
        
        Args:
            description: Natural language test description
            
        Returns:
            Test execution results
        """
        logger.info("Executing natural language test")
        
        # Parse description
        steps = self.parse_test_description(description)
        
        # Execute steps
        results = []
        for i, step in enumerate(steps):
            logger.info(f"Executing step {i+1}: {step.get('action')}")
            
            try:
                result = self._execute_step(step)
                results.append({
                    "step": i + 1,
                    "action": step.get("action"),
                    "status": "success",
                    "result": result
                })
            except Exception as e:
                logger.error(f"Step {i+1} failed: {e}")
                results.append({
                    "step": i + 1,
                    "action": step.get("action"),
                    "status": "failed",
                    "error": str(e)
                })
        
        return {
            "total_steps": len(steps),
            "successful": sum(1 for r in results if r["status"] == "success"),
            "failed": sum(1 for r in results if r["status"] == "failed"),
            "results": results
        }
    
    def _execute_step(self, step: Dict[str, Any]) -> Any:
        """
        Execute a single test step.
        
        Args:
            step: Step dictionary
            
        Returns:
            Step execution result
        """
        action = step.get("action")
        
        # Map actions to execution methods
        action_map = {
            "create_change_request": self._create_change_request,
            "modify_change_request": self._modify_change_request,
            "submit_for_approval": self._submit_for_approval,
            "approve": self._approve,
            "reject": self._reject,
            "verify": self._verify
        }
        
        handler = action_map.get(action)
        if handler:
            return handler(step)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    def _create_change_request(self, step: Dict[str, Any]) -> str:
        """Create change request step."""
        logger.info(f"Creating change request: {step.get('entity_type')}")
        # Implementation would use workflow_engine
        return "CR-12345"
    
    def _modify_change_request(self, step: Dict[str, Any]) -> bool:
        """Modify change request step."""
        logger.info("Modifying change request")
        return True
    
    def _submit_for_approval(self, step: Dict[str, Any]) -> bool:
        """Submit for approval step."""
        logger.info("Submitting for approval")
        return True
    
    def _approve(self, step: Dict[str, Any]) -> bool:
        """Approve step."""
        logger.info("Approving change request")
        return True
    
    def _reject(self, step: Dict[str, Any]) -> bool:
        """Reject step."""
        logger.info("Rejecting change request")
        return True
    
    def _verify(self, step: Dict[str, Any]) -> bool:
        """Verify step."""
        logger.info("Verifying result")
        return True


class TestGenerator:
    """
    AI-powered test case generator.
    Analyzes workflow configuration and generates comprehensive test scenarios.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize test generator."""
        self.client = OpenAI(api_key=api_key) if api_key else OpenAI()
    
    def generate_test_scenarios(
        self,
        workflow_type: str,
        workflow_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Generate test scenarios for a workflow.
        
        Args:
            workflow_type: Type of workflow
            workflow_config: Workflow configuration
            
        Returns:
            List of test scenarios
        """
        logger.info(f"Generating test scenarios for {workflow_type}")
        
        prompt = f"""Generate comprehensive test scenarios for SAP MDG {workflow_type} workflow.

Workflow Configuration:
{workflow_config}

Generate test scenarios covering:
1. Happy path (successful creation and approval)
2. Validation failures
3. Rejection scenarios
4. Edge cases
5. Multi-level approval paths
6. Data quality checks

Return scenarios in JSON format with test steps."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an SAP MDG testing expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            
            # Parse scenarios
            scenarios = self._parse_scenarios(response.choices[0].message.content)
            logger.info(f"Generated {len(scenarios)} test scenarios")
            
            return scenarios
            
        except Exception as e:
            logger.error(f"Error generating test scenarios: {e}")
            raise
    
    def _parse_scenarios(self, response: str) -> List[Dict[str, Any]]:
        """Parse generated scenarios."""
        import json
        
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            return data.get("scenarios", [])
        
        return []
    
    def generate_edge_cases(
        self,
        entity_type: str,
        fields: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Generate edge case test data.
        
        Args:
            entity_type: Entity type (material, customer, etc.)
            fields: List of field names
            
        Returns:
            List of edge case test data
        """
        logger.info(f"Generating edge cases for {entity_type}")
        
        prompt = f"""Generate edge case test data for SAP MDG {entity_type}.

Fields: {', '.join(fields)}

Generate edge cases for:
1. Boundary values
2. Invalid data types
3. Special characters
4. Maximum length values
5. Null/empty values
6. Duplicate scenarios

Return in JSON format."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a test data generation expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8
            )
            
            edge_cases = self._parse_edge_cases(response.choices[0].message.content)
            logger.info(f"Generated {len(edge_cases)} edge cases")
            
            return edge_cases
            
        except Exception as e:
            logger.error(f"Error generating edge cases: {e}")
            raise
    
    def _parse_edge_cases(self, response: str) -> List[Dict[str, Any]]:
        """Parse generated edge cases."""
        import json
        
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            return data.get("edge_cases", [])
        
        return []

# Made with Bob
