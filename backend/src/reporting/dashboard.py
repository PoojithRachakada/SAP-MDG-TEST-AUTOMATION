"""
Test Reporting and Analytics Dashboard
Provides comprehensive test execution reporting and analytics
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TestStatus(Enum):
    """Test execution status."""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    IN_PROGRESS = "in_progress"


@dataclass
class TestResult:
    """Individual test result."""
    test_id: str
    test_name: str
    workflow_type: str
    status: TestStatus
    duration: float  # seconds
    executed_at: datetime
    executed_by: str
    error_message: Optional[str] = None
    screenshots: List[str] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)
    steps: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class TestSuite:
    """Test suite results."""
    suite_id: str
    suite_name: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    duration: float
    executed_at: datetime
    results: List[TestResult] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_tests == 0:
            return 0.0
        return (self.passed / self.total_tests) * 100
    
    @property
    def failure_rate(self) -> float:
        """Calculate failure rate."""
        if self.total_tests == 0:
            return 0.0
        return (self.failed / self.total_tests) * 100


class TestDashboard:
    """
    Test execution dashboard and analytics.
    Provides insights into test execution, trends, and bottlenecks.
    """
    
    def __init__(self):
        """Initialize dashboard."""
        self.test_suites: List[TestSuite] = []
        self.test_results: List[TestResult] = []
    
    def add_test_result(self, result: TestResult):
        """Add test result to dashboard."""
        self.test_results.append(result)
        logger.info(f"Added test result: {result.test_name} - {result.status.value}")
    
    def add_test_suite(self, suite: TestSuite):
        """Add test suite to dashboard."""
        self.test_suites.append(suite)
        logger.info(f"Added test suite: {suite.suite_name}")
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get overall test execution summary.
        
        Returns:
            Summary dictionary
        """
        total_tests = len(self.test_results)
        passed = sum(1 for r in self.test_results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in self.test_results if r.status == TestStatus.FAILED)
        skipped = sum(1 for r in self.test_results if r.status == TestStatus.SKIPPED)
        
        total_duration = sum(r.duration for r in self.test_results)
        avg_duration = total_duration / total_tests if total_tests > 0 else 0
        
        return {
            "total_tests": total_tests,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "success_rate": (passed / total_tests * 100) if total_tests > 0 else 0,
            "total_duration": total_duration,
            "average_duration": avg_duration,
            "last_execution": max(
                (r.executed_at for r in self.test_results),
                default=None
            )
        }
    
    def get_workflow_statistics(self) -> Dict[str, Dict[str, Any]]:
        """
        Get statistics by workflow type.
        
        Returns:
            Dictionary of workflow statistics
        """
        workflows: Dict[str, List[TestResult]] = {}
        
        for result in self.test_results:
            if result.workflow_type not in workflows:
                workflows[result.workflow_type] = []
            workflows[result.workflow_type].append(result)
        
        stats = {}
        for workflow_type, results in workflows.items():
            total = len(results)
            passed = sum(1 for r in results if r.status == TestStatus.PASSED)
            failed = sum(1 for r in results if r.status == TestStatus.FAILED)
            
            stats[workflow_type] = {
                "total_tests": total,
                "passed": passed,
                "failed": failed,
                "success_rate": (passed / total * 100) if total > 0 else 0,
                "avg_duration": sum(r.duration for r in results) / total if total > 0 else 0
            }
        
        return stats
    
    def get_failure_analysis(self) -> List[Dict[str, Any]]:
        """
        Analyze test failures.
        
        Returns:
            List of failure analysis
        """
        failed_tests = [r for r in self.test_results if r.status == TestStatus.FAILED]
        
        # Group by error message
        error_groups: Dict[str, List[TestResult]] = {}
        for result in failed_tests:
            error = result.error_message or "Unknown error"
            if error not in error_groups:
                error_groups[error] = []
            error_groups[error].append(result)
        
        analysis = []
        for error, results in error_groups.items():
            analysis.append({
                "error": error,
                "count": len(results),
                "affected_tests": [r.test_name for r in results],
                "workflow_types": list(set(r.workflow_type for r in results))
            })
        
        # Sort by count
        analysis.sort(key=lambda x: x["count"], reverse=True)
        
        return analysis
    
    def get_trend_data(self, days: int = 7) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get test execution trends over time.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Trend data by day
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_results = [
            r for r in self.test_results
            if r.executed_at >= cutoff_date
        ]
        
        # Group by date
        daily_data: Dict[str, List[TestResult]] = {}
        for result in recent_results:
            date_key = result.executed_at.strftime("%Y-%m-%d")
            if date_key not in daily_data:
                daily_data[date_key] = []
            daily_data[date_key].append(result)
        
        # Calculate daily statistics
        trends = []
        for date, results in sorted(daily_data.items()):
            total = len(results)
            passed = sum(1 for r in results if r.status == TestStatus.PASSED)
            failed = sum(1 for r in results if r.status == TestStatus.FAILED)
            
            trends.append({
                "date": date,
                "total_tests": total,
                "passed": passed,
                "failed": failed,
                "success_rate": (passed / total * 100) if total > 0 else 0
            })
        
        return {"daily_trends": trends}
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get performance metrics.
        
        Returns:
            Performance metrics
        """
        if not self.test_results:
            return {}
        
        durations = [r.duration for r in self.test_results]
        durations.sort()
        
        return {
            "min_duration": min(durations),
            "max_duration": max(durations),
            "avg_duration": sum(durations) / len(durations),
            "median_duration": durations[len(durations) // 2],
            "p95_duration": durations[int(len(durations) * 0.95)],
            "p99_duration": durations[int(len(durations) * 0.99)]
        }
    
    def get_bottleneck_analysis(self) -> List[Dict[str, Any]]:
        """
        Identify workflow bottlenecks.
        
        Returns:
            List of bottlenecks
        """
        # Analyze step durations
        step_durations: Dict[str, List[float]] = {}
        
        for result in self.test_results:
            for step in result.steps:
                step_name = step.get("name", "unknown")
                duration = step.get("duration", 0)
                
                if step_name not in step_durations:
                    step_durations[step_name] = []
                step_durations[step_name].append(duration)
        
        bottlenecks = []
        for step_name, durations in step_durations.items():
            avg_duration = sum(durations) / len(durations)
            max_duration = max(durations)
            
            bottlenecks.append({
                "step": step_name,
                "avg_duration": avg_duration,
                "max_duration": max_duration,
                "execution_count": len(durations)
            })
        
        # Sort by average duration
        bottlenecks.sort(key=lambda x: x["avg_duration"], reverse=True)
        
        return bottlenecks[:10]  # Top 10 bottlenecks
    
    def export_report(self, format: str = "json") -> str:
        """
        Export dashboard report.
        
        Args:
            format: Export format (json, html, pdf)
            
        Returns:
            Report content or file path
        """
        report_data = {
            "summary": self.get_summary(),
            "workflow_statistics": self.get_workflow_statistics(),
            "failure_analysis": self.get_failure_analysis(),
            "trends": self.get_trend_data(),
            "performance_metrics": self.get_performance_metrics(),
            "bottlenecks": self.get_bottleneck_analysis()
        }
        
        if format == "json":
            import json
            return json.dumps(report_data, indent=2, default=str)
        elif format == "html":
            return self._generate_html_report(report_data)
        elif format == "pdf":
            return self._generate_pdf_report(report_data)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _generate_html_report(self, data: Dict[str, Any]) -> str:
        """Generate HTML report."""
        summary = data["summary"]
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>SAP MDG Test Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .summary {{ background: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .metric {{ display: inline-block; margin: 10px; padding: 15px; background: white; border-radius: 5px; }}
                .passed {{ color: green; }}
                .failed {{ color: red; }}
                table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #4CAF50; color: white; }}
            </style>
        </head>
        <body>
            <h1>SAP MDG Test Automation Report</h1>
            <div class="summary">
                <h2>Summary</h2>
                <div class="metric">
                    <strong>Total Tests:</strong> {summary['total_tests']}
                </div>
                <div class="metric passed">
                    <strong>Passed:</strong> {summary['passed']}
                </div>
                <div class="metric failed">
                    <strong>Failed:</strong> {summary['failed']}
                </div>
                <div class="metric">
                    <strong>Success Rate:</strong> {summary['success_rate']:.2f}%
                </div>
            </div>
            
            <h2>Workflow Statistics</h2>
            <table>
                <tr>
                    <th>Workflow Type</th>
                    <th>Total Tests</th>
                    <th>Passed</th>
                    <th>Failed</th>
                    <th>Success Rate</th>
                </tr>
        """
        
        for workflow, stats in data["workflow_statistics"].items():
            html += f"""
                <tr>
                    <td>{workflow}</td>
                    <td>{stats['total_tests']}</td>
                    <td class="passed">{stats['passed']}</td>
                    <td class="failed">{stats['failed']}</td>
                    <td>{stats['success_rate']:.2f}%</td>
                </tr>
            """
        
        html += """
            </table>
        </body>
        </html>
        """
        
        return html
    
    def _generate_pdf_report(self, data: Dict[str, Any]) -> str:
        """Generate PDF report."""
        # This would use a library like reportlab in real implementation
        logger.info("Generating PDF report")
        return "report.pdf"

# Made with Bob
