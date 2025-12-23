"""DOM Densification - Reduces HTML to semantic interactive elements."""

from typing import List, Optional
from bs4 import BeautifulSoup, Tag, Comment
from playwright.async_api import Page

from ..types.schemas import DOMElement


class DOMDensifier:
    """Densifies DOM by extracting only interactive and semantic elements.
    
    This reduces token count by 90% while preserving actionable information.
    """
    
    INTERACTIVE_TAGS = {"button", "a", "input", "textarea", "select", "option", "form"}
    SEMANTIC_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "span", "div", "label"}
    REMOVE_TAGS = {"script", "style", "svg", "noscript", "iframe"}
    INTERACTIVE_ROLES = {"button", "link", "textbox", "searchbox", "combobox", "listbox"}
    
    @staticmethod
    async def densify(page: Page) -> List[DOMElement]:
        """Extract and densify DOM from page.
        
        Args:
            page: Playwright page instance
            
        Returns:
            List of densified DOM elements
        """
        html = await page.content()
        soup = BeautifulSoup(html, "html.parser")
        
        # Remove unwanted tags
        for tag_name in DOMDensifier.REMOVE_TAGS:
            for tag in soup.find_all(tag_name):
                tag.decompose()
        
        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()
        
        elements = []
        element_id = 0
        
        for tag in soup.find_all(True):
            if DOMDensifier._should_include(tag):
                element = DOMDensifier._extract_element(tag, element_id)
                if element:
                    elements.append(element)
                    element_id += 1
        
        return elements
    
    @staticmethod
    def _should_include(tag: Tag) -> bool:
        """Determine if tag should be included in densified DOM.
        
        Args:
            tag: BeautifulSoup tag
            
        Returns:
            True if tag should be included
        """
        # Always include interactive elements
        if tag.name in DOMDensifier.INTERACTIVE_TAGS:
            return True
        
        # Include elements with interactive roles
        role = tag.get("role", "")
        if role in DOMDensifier.INTERACTIVE_ROLES:
            return True
        
        # Include semantic tags with meaningful text
        if tag.name in DOMDensifier.SEMANTIC_TAGS:
            text = tag.get_text(strip=True)
            if text and len(text) > 2 and len(text) < 200:
                return True
        
        return False
    
    @staticmethod
    def _extract_element(tag: Tag, element_id: int) -> Optional[DOMElement]:
        """Extract element information.
        
        Args:
            tag: BeautifulSoup tag
            element_id: Unique element identifier
            
        Returns:
            DOMElement or None
        """
        text = tag.get_text(strip=True)
        
        # Extract relevant attributes
        attributes = {}
        for attr in ["id", "class", "name", "type", "placeholder", "value", "href", "aria-label"]:
            value = tag.get(attr)
            if value:
                if isinstance(value, list):
                    attributes[attr] = " ".join(value)
                else:
                    attributes[attr] = str(value)
        
        # Generate selectors
        css_selector = DOMDensifier._generate_css_selector(tag, attributes)
        xpath = DOMDensifier._generate_xpath(tag, attributes)
        
        return DOMElement(
            element_id=element_id,
            tag=tag.name,
            text=text[:200],  # Limit text length
            attributes=attributes,
            css=css_selector,
            xpath=xpath,
            role=tag.get("role")
        )
    
    @staticmethod
    def _generate_css_selector(tag: Tag, attributes: dict) -> str:
        """Generate CSS selector for element.
        
        Args:
            tag: BeautifulSoup tag
            attributes: Element attributes
            
        Returns:
            CSS selector string
        """
        if "id" in attributes:
            return f"#{attributes['id']}"
        
        selector = tag.name
        if "class" in attributes:
            classes = attributes["class"].split()[:2]  # Use first 2 classes
            selector += "." + ".".join(classes)
        
        if "name" in attributes:
            selector += f"[name='{attributes['name']}']"
        
        return selector
    
    @staticmethod
    def _generate_xpath(tag: Tag, attributes: dict) -> str:
        """Generate XPath for element.
        
        Args:
            tag: BeautifulSoup tag
            attributes: Element attributes
            
        Returns:
            XPath string
        """
        if "id" in attributes:
            return f"//*[@id='{attributes['id']}']"
        
        xpath = f"//{tag.name}"
        if "name" in attributes:
            xpath += f"[@name='{attributes['name']}']"
        elif "class" in attributes:
            classes = attributes["class"].split()[0]
            xpath += f"[contains(@class, '{classes}')]"
        
        return xpath
    
    @staticmethod
    def format_for_llm(elements: List[DOMElement]) -> str:
        """Format densified elements for LLM consumption.
        
        Args:
            elements: List of DOM elements
            
        Returns:
            Formatted string representation
        """
        output = []
        for elem in elements:
            attrs_str = ", ".join([f"{k}='{v}'" for k, v in elem.attributes.items()])
            output.append(
                f"Element {elem.element_id}:\n"
                f"  tag: {elem.tag}\n"
                f"  text: \"{elem.text}\"\n"
                f"  attributes: {{{attrs_str}}}\n"
                f"  css: \"{elem.css}\"\n"
                f"  xpath: \"{elem.xpath}\"\n"
            )
        
        return "\n".join(output)
