from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class UIActionType(str, Enum):
    CLICK = "click"
    TYPE = "type"
    SELECT = "select"
    HOVER = "hover"
    SCROLL = "scroll"
    WAIT = "wait"
    NAVIGATE = "navigate"


class HTTPMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


class AssertionType(str, Enum):
    ELEMENT_VISIBLE = "element_visible"
    ELEMENT_VALUE = "element_value"
    API_CALLED = "api_called"
    API_RESPONSE = "api_response"
    NETWORK_IDLE = "network_idle"
    TEXT_CONTENT = "text_content"
    ATTRIBUTE_VALUE = "attribute_value"
    HTTP_STATUS = "http_status"


@dataclass
class UIAction:
    type: UIActionType
    selector: str
    value: Optional[str] = None
    wait_time_ms: int = 0
    description: str = ""

    def __str__(self) -> str:
        if self.value:
            return f"{self.type.value}({self.selector}, {self.value})"
        return f"{self.type.value}({self.selector})"


@dataclass
class MockResponse:
    status_code: int = 200
    headers: Dict[str, str] = field(default_factory=dict)
    body: Dict[str, Any] = field(default_factory=dict)
    delay_ms: int = 0

    def __post_init__(self):
        if not self.headers:
            self.headers = {"Content-Type": "application/json"}


@dataclass
class APIStub:
    method: HTTPMethod
    path: str
    request_body: Optional[Dict[str, Any]] = None
    response: MockResponse = field(default_factory=MockResponse)
    delay_ms: int = 0
    description: str = ""

    def __post_init__(self):
        if self.response is None:
            self.response = MockResponse()

    def __str__(self) -> str:
        return f"{self.method.value} {self.path}"


@dataclass
class TestAssertion:
    type: AssertionType
    target: str
    expected_value: Optional[Any] = None
    description: str = ""

    def __str__(self) -> str:
        if self.expected_value is not None:
            return f"assert {self.target} == {self.expected_value}"
        return f"assert {self.target}"


@dataclass
class HybridTestCase:
    name: str
    description: str = ""
    ui_actions: List[UIAction] = field(default_factory=list)
    api_stubs: List[APIStub] = field(default_factory=list)
    assertions: List[TestAssertion] = field(default_factory=list)
    setup_code: str = ""
    teardown_code: str = ""
    tags: List[str] = field(default_factory=list)

    def add_ui_action(self, action: UIAction) -> None:
        self.ui_actions.append(action)

    def add_api_stub(self, stub: APIStub) -> None:
        self.api_stubs.append(stub)

    def add_assertion(self, assertion: TestAssertion) -> None:
        self.assertions.append(assertion)


@dataclass
class HybridTestSuite:
    name: str
    test_cases: List[HybridTestCase] = field(default_factory=list)
    base_url: str = "http://localhost:3000"
    timeout_ms: int = 30000
    headless: bool = True
    setup_code: str = ""
    teardown_code: str = ""

    def add_test_case(self, test_case: HybridTestCase) -> None:
        self.test_cases.append(test_case)

    def test_count(self) -> int:
        return len(self.test_cases)
