"""
SAP WebDynpro Automation Driver
Handles WebDynpro-specific element location and interaction
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from typing import Optional, List, Dict, Any
import time
import logging
import re

logger = logging.getLogger(__name__)


class WebDynproDriver:
    """
    Custom Selenium driver for SAP WebDynpro applications.
    Handles dynamic IDs, complex DOM structures, and WebDynpro-specific controls.
    """
    
    def __init__(self, base_url: str, headless: bool = False):
        """
        Initialize WebDynpro driver.
        
        Args:
            base_url: SAP system base URL
            headless: Run browser in headless mode
        """
        self.base_url = base_url
        self.driver = self._init_driver(headless)
        self.wait = WebDriverWait(self.driver, 30)
        self.session_id = None
        
    def _init_driver(self, headless: bool) -> webdriver.Chrome:
        """Initialize Chrome driver with WebDynpro-optimized settings."""
        options = webdriver.ChromeOptions()
        
        if headless:
            options.add_argument('--headless')
        
        # Optimize for WebDynpro
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--start-maximized')
        
        # Handle SSL certificates
        options.add_argument('--ignore-certificate-errors')
        
        driver = webdriver.Chrome(options=options)
        driver.implicitly_wait(10)
        
        return driver
    
    def login(self, username: str, password: str, client: str, language: str = "EN"):
        """
        Login to SAP system.
        
        Args:
            username: SAP username
            password: SAP password
            client: SAP client number
            language: Language code (default: EN)
        """
        logger.info(f"Logging in as {username} to client {client}")
        
        self.driver.get(self.base_url)
        
        # Wait for login page
        self.wait.until(EC.presence_of_element_located((By.ID, "sap-user")))
        
        # Fill login form
        self.driver.find_element(By.ID, "sap-user").send_keys(username)
        self.driver.find_element(By.ID, "sap-password").send_keys(password)
        self.driver.find_element(By.ID, "sap-client").clear()
        self.driver.find_element(By.ID, "sap-client").send_keys(client)
        self.driver.find_element(By.ID, "sap-language").clear()
        self.driver.find_element(By.ID, "sap-language").send_keys(language)
        
        # Submit
        self.driver.find_element(By.ID, "LOGON_BUTTON").click()
        
        # Wait for home page
        time.sleep(3)
        logger.info("Login successful")
        
    def navigate_to_transaction(self, transaction_code: str):
        """
        Navigate to SAP transaction.
        
        Args:
            transaction_code: SAP transaction code (e.g., MDG_BS_MAT)
        """
        logger.info(f"Navigating to transaction {transaction_code}")
        
        # Find and click transaction field
        tx_field = self.find_element_by_webdynpro_id("WD01", "okcd")
        if tx_field:
            tx_field.clear()
            tx_field.send_keys(f"/n{transaction_code}")
            tx_field.submit()
            time.sleep(2)
        else:
            # Alternative: Use menu navigation
            self._navigate_via_menu(transaction_code)
    
    def find_element_by_webdynpro_id(self, view_id: str, element_id: str) -> Optional[Any]:
        """
        Find WebDynpro element by view and element ID.
        WebDynpro generates dynamic IDs like: WD01::View::Element
        
        Args:
            view_id: WebDynpro view ID
            element_id: Element ID within the view
            
        Returns:
            WebElement or None
        """
        # Try exact match first
        try:
            element = self.driver.find_element(By.ID, f"{view_id}::{element_id}")
            return element
        except NoSuchElementException:
            pass
        
        # Try partial match with regex
        pattern = f".*{view_id}.*{element_id}.*"
        elements = self.driver.find_elements(By.XPATH, f"//*[contains(@id, '{element_id}')]")
        
        for elem in elements:
            if re.search(pattern, elem.get_attribute('id') or ''):
                return elem
        
        logger.warning(f"Element not found: {view_id}::{element_id}")
        return None
    
    def find_element_by_label(self, label_text: str) -> Optional[Any]:
        """
        Find input element by its label text.
        Useful for WebDynpro forms where labels are separate from inputs.
        
        Args:
            label_text: Text of the label
            
        Returns:
            Associated input element or None
        """
        try:
            # Find label
            label = self.driver.find_element(
                By.XPATH, 
                f"//label[contains(text(), '{label_text}')]"
            )
            
            # Get associated input via 'for' attribute
            input_id = label.get_attribute('for')
            if input_id:
                return self.driver.find_element(By.ID, input_id)
            
            # Alternative: Find next input sibling
            return label.find_element(By.XPATH, "following::input[1]")
            
        except NoSuchElementException:
            logger.warning(f"Element with label '{label_text}' not found")
            return None
    
    def set_input_field(self, field_id: str, value: str, by_label: bool = False):
        """
        Set value in input field.
        
        Args:
            field_id: Field ID or label text
            value: Value to set
            by_label: If True, find by label text instead of ID
        """
        if by_label:
            element = self.find_element_by_label(field_id)
        else:
            element = self.driver.find_element(By.ID, field_id)
        
        if element:
            element.clear()
            element.send_keys(value)
            logger.debug(f"Set field {field_id} = {value}")
        else:
            raise NoSuchElementException(f"Field {field_id} not found")
    
    def click_button(self, button_id: str = None, button_text: str = None):
        """
        Click button by ID or text.
        
        Args:
            button_id: Button ID
            button_text: Button text (alternative to ID)
        """
        if button_id:
            button = self.driver.find_element(By.ID, button_id)
        elif button_text:
            button = self.driver.find_element(
                By.XPATH, 
                f"//button[contains(text(), '{button_text}')]"
            )
        else:
            raise ValueError("Either button_id or button_text must be provided")
        
        button.click()
        logger.debug(f"Clicked button: {button_id or button_text}")
        time.sleep(1)
    
    def select_dropdown_value(self, dropdown_id: str, value: str):
        """
        Select value from WebDynpro dropdown.
        
        Args:
            dropdown_id: Dropdown element ID
            value: Value to select
        """
        dropdown = self.driver.find_element(By.ID, dropdown_id)
        dropdown.click()
        time.sleep(0.5)
        
        # Find and click option
        option = self.driver.find_element(
            By.XPATH,
            f"//li[@role='option' and contains(text(), '{value}')]"
        )
        option.click()
        logger.debug(f"Selected dropdown {dropdown_id} = {value}")
    
    def get_table_data(self, table_id: str) -> List[Dict[str, str]]:
        """
        Extract data from WebDynpro table.
        
        Args:
            table_id: Table element ID
            
        Returns:
            List of dictionaries representing table rows
        """
        table = self.driver.find_element(By.ID, table_id)
        
        # Get headers
        headers = []
        header_cells = table.find_elements(By.XPATH, ".//th")
        for cell in header_cells:
            headers.append(cell.text)
        
        # Get rows
        rows = []
        row_elements = table.find_elements(By.XPATH, ".//tbody/tr")
        
        for row in row_elements:
            cells = row.find_elements(By.XPATH, ".//td")
            row_data = {}
            for i, cell in enumerate(cells):
                if i < len(headers):
                    row_data[headers[i]] = cell.text
            rows.append(row_data)
        
        return rows
    
    def click_table_row(self, table_id: str, row_index: int):
        """
        Click a specific row in a WebDynpro table.
        
        Args:
            table_id: Table element ID
            row_index: Row index (0-based)
        """
        table = self.driver.find_element(By.ID, table_id)
        rows = table.find_elements(By.XPATH, ".//tbody/tr")
        
        if row_index < len(rows):
            rows[row_index].click()
            logger.debug(f"Clicked table row {row_index}")
        else:
            raise IndexError(f"Row index {row_index} out of range")
    
    def wait_for_processing(self, timeout: int = 60):
        """
        Wait for WebDynpro processing to complete.
        Looks for loading indicators and busy states.
        
        Args:
            timeout: Maximum wait time in seconds
        """
        logger.debug("Waiting for processing to complete...")
        
        # Wait for loading spinner to disappear
        try:
            self.wait.until_not(
                EC.presence_of_element_located((By.CLASS_NAME, "urBusyIndicator"))
            )
        except TimeoutException:
            pass
        
        # Wait for any AJAX calls
        time.sleep(1)
        
        # Check for error messages
        self._check_for_errors()
    
    def _check_for_errors(self):
        """Check for error messages on the page."""
        try:
            error_elements = self.driver.find_elements(
                By.XPATH,
                "//*[contains(@class, 'urMsgBarError')]"
            )
            
            if error_elements:
                error_text = error_elements[0].text
                logger.error(f"SAP Error: {error_text}")
                raise Exception(f"SAP Error: {error_text}")
                
        except NoSuchElementException:
            pass
    
    def take_screenshot(self, filename: str):
        """
        Take screenshot of current page.
        
        Args:
            filename: Path to save screenshot
        """
        self.driver.save_screenshot(filename)
        logger.info(f"Screenshot saved: {filename}")
    
    def get_page_title(self) -> str:
        """Get current page title."""
        return self.driver.title
    
    def switch_to_frame(self, frame_id: str):
        """
        Switch to iframe (common in WebDynpro).
        
        Args:
            frame_id: Frame ID or name
        """
        frame = self.driver.find_element(By.ID, frame_id)
        self.driver.switch_to.frame(frame)
        logger.debug(f"Switched to frame: {frame_id}")
    
    def switch_to_default_content(self):
        """Switch back to main content from iframe."""
        self.driver.switch_to.default_content()
    
    def close(self):
        """Close browser and cleanup."""
        logger.info("Closing WebDynpro driver")
        if self.driver:
            self.driver.quit()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


class WebDynproElementLocator:
    """
    Advanced element locator for WebDynpro applications.
    Uses multiple strategies to find elements reliably.
    """
    
    @staticmethod
    def find_by_semantic_id(driver: webdriver.Chrome, semantic_id: str) -> Optional[Any]:
        """
        Find element by semantic ID (WebDynpro concept).
        
        Args:
            driver: Selenium WebDriver
            semantic_id: Semantic ID of the element
            
        Returns:
            WebElement or None
        """
        strategies = [
            (By.ID, semantic_id),
            (By.XPATH, f"//*[@data-semantic-id='{semantic_id}']"),
            (By.XPATH, f"//*[contains(@id, '{semantic_id}')]"),
        ]
        
        for by, value in strategies:
            try:
                return driver.find_element(by, value)
            except NoSuchElementException:
                continue
        
        return None
    
    @staticmethod
    def find_by_text_content(driver: webdriver.Chrome, text: str, tag: str = "*") -> Optional[Any]:
        """
        Find element by its text content.
        
        Args:
            driver: Selenium WebDriver
            text: Text to search for
            tag: HTML tag to search within (default: any)
            
        Returns:
            WebElement or None
        """
        try:
            return driver.find_element(
                By.XPATH,
                f"//{tag}[contains(text(), '{text}')]"
            )
        except NoSuchElementException:
            return None

# Made with Bob
