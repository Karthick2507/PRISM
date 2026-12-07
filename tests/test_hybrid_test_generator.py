import json
import pytest

from prism.hybrid_test_generator.models import (
    APIStub,
    AssertionType,
    HTTPMethod,
    HybridTestCase,
    HybridTestSuite,
    MockResponse,
    TestAssertion,
    UIAction,
    UIActionType,
)
from prism.hybrid_test_generator.generator import (
    HybridTestGenerator,
    PythonHybridTestGenerator,
    TypeScriptHybridTestGenerator,
)


class TestUIAction:
    def test_ui_action_click(self):
        action = UIAction(type=UIActionType.CLICK, selector=".submit-btn")
        assert action.type == UIActionType.CLICK
        assert action.selector == ".submit-btn"
        assert "click" in str(action)

    def test_ui_action_type(self):
        action = UIAction(type=UIActionType.TYPE, selector="input#email", value="test@example.com")
        assert action.value == "test@example.com"
        assert "TYPE" in str(action).upper()

    def test_ui_action_navigate(self):
        action = UIAction(type=UIActionType.NAVIGATE, selector="", value="http://localhost:3000")
        assert action.value == "http://localhost:3000"


class TestMockResponse:
    def test_mock_response_default(self):
        response = MockResponse()
        assert response.status_code == 200
        assert response.headers == {"Content-Type": "application/json"}
        assert response.body == {}

    def test_mock_response_custom(self):
        body = {"id": 1, "name": "Test"}
        response = MockResponse(status_code=201, body=body)
        assert response.status_code == 201
        assert response.body == body

    def test_mock_response_with_delay(self):
        response = MockResponse(status_code=200, delay_ms=500)
        assert response.delay_ms == 500


class TestAPIStub:
    def test_api_stub_creation(self):
        response = MockResponse(status_code=200, body={"id": 1})
        stub = APIStub(method=HTTPMethod.GET, path="/api/users/1", response=response)
        assert stub.method == HTTPMethod.GET
        assert stub.path == "/api/users/1"
        assert "GET" in str(stub)

    def test_api_stub_post_with_request(self):
        request = {"name": "Test User", "email": "test@example.com"}
        response = MockResponse(status_code=201, body={"id": 1, **request})
        stub = APIStub(
            method=HTTPMethod.POST,
            path="/api/users",
            request_body=request,
            response=response,
        )
        assert stub.method == HTTPMethod.POST
        assert stub.request_body == request

    def test_api_stub_default_response(self):
        stub = APIStub(method=HTTPMethod.GET, path="/api/test")
        assert stub.response.status_code == 200
        assert stub.response.headers == {"Content-Type": "application/json"}


class TestTestAssertion:
    def test_assertion_element_visible(self):
        assertion = TestAssertion(type=AssertionType.ELEMENT_VISIBLE, target=".success-message")
        assert assertion.type == AssertionType.ELEMENT_VISIBLE
        assert assertion.target == ".success-message"

    def test_assertion_with_expected_value(self):
        assertion = TestAssertion(
            type=AssertionType.HTTP_STATUS,
            target="status",
            expected_value=200,
        )
        assert assertion.expected_value == 200

    def test_assertion_text_content(self):
        assertion = TestAssertion(
            type=AssertionType.TEXT_CONTENT,
            target=".message",
            expected_value="Success!",
            description="Check success message",
        )
        assert assertion.description == "Check success message"


class TestHybridTestCase:
    def test_test_case_creation(self):
        test_case = HybridTestCase(name="Test Login Flow", description="User login scenario")
        assert test_case.name == "Test Login Flow"
        assert len(test_case.ui_actions) == 0
        assert len(test_case.api_stubs) == 0

    def test_add_ui_action(self):
        test_case = HybridTestCase(name="Test Action")
        action = UIAction(type=UIActionType.CLICK, selector=".btn")
        test_case.add_ui_action(action)
        assert len(test_case.ui_actions) == 1
        assert test_case.ui_actions[0] == action

    def test_add_api_stub(self):
        test_case = HybridTestCase(name="Test API Stub")
        stub = APIStub(method=HTTPMethod.GET, path="/api/data")
        test_case.add_api_stub(stub)
        assert len(test_case.api_stubs) == 1
        assert test_case.api_stubs[0] == stub

    def test_add_assertion(self):
        test_case = HybridTestCase(name="Test Assertion")
        assertion = TestAssertion(type=AssertionType.ELEMENT_VISIBLE, target=".result")
        test_case.add_assertion(assertion)
        assert len(test_case.assertions) == 1
        assert test_case.assertions[0] == assertion

    def test_test_case_with_setup_teardown(self):
        test_case = HybridTestCase(
            name="Test Setup Teardown",
            setup_code="browser.initialize()",
            teardown_code="browser.cleanup()",
        )
        assert test_case.setup_code == "browser.initialize()"
        assert test_case.teardown_code == "browser.cleanup()"


class TestHybridTestSuite:
    def test_suite_creation(self):
        suite = HybridTestSuite(name="Login Tests")
        assert suite.name == "Login Tests"
        assert suite.base_url == "http://localhost:3000"
        assert suite.test_count() == 0

    def test_add_test_case(self):
        suite = HybridTestSuite(name="UI Tests")
        test_case = HybridTestCase(name="Test 1")
        suite.add_test_case(test_case)
        assert suite.test_count() == 1

    def test_suite_configuration(self):
        suite = HybridTestSuite(
            name="E2E Tests",
            base_url="https://api.example.com",
            timeout_ms=60000,
            headless=False,
        )
        assert suite.base_url == "https://api.example.com"
        assert suite.timeout_ms == 60000
        assert suite.headless is False

    def test_multiple_test_cases(self):
        suite = HybridTestSuite(name="Full Suite")
        for i in range(3):
            test_case = HybridTestCase(name=f"Test {i + 1}")
            suite.add_test_case(test_case)
        assert suite.test_count() == 3


class TestPythonHybridTestGenerator:
    def test_generator_initialization(self):
        generator = PythonHybridTestGenerator()
        assert generator.use_pytest is True

    def test_generate_imports(self):
        generator = PythonHybridTestGenerator()
        imports = generator._generate_imports()
        assert "pytest" in imports
        assert "unittest.mock" in imports

    def test_generate_fixtures(self):
        generator = PythonHybridTestGenerator()
        suite = HybridTestSuite(name="Test Suite")
        fixtures = generator._generate_fixtures(suite)
        assert "browser" in fixtures
        assert "api_client" in fixtures

    def test_generate_simple_test(self):
        generator = PythonHybridTestGenerator()
        test_case = HybridTestCase(name="TestSimpleFlow")
        test_case.add_ui_action(UIAction(type=UIActionType.NAVIGATE, selector="", value="http://localhost:3000"))
        test_case.add_assertion(TestAssertion(type=AssertionType.ELEMENT_VISIBLE, target=".content"))

        suite = HybridTestSuite(name="Test Suite")
        suite.add_test_case(test_case)

        code = generator.generate_test_file(suite)
        assert "def test_test_simple_flow" in code
        assert "navigate" in code or ".goto" not in code
        assert "@pytest.fixture" in code

    def test_generate_test_with_api_mocks(self):
        generator = PythonHybridTestGenerator()
        test_case = HybridTestCase(name="TestWithAPI")

        stub = APIStub(
            method=HTTPMethod.POST,
            path="/api/users",
            response=MockResponse(status_code=201, body={"id": 1, "name": "Test"}),
        )
        test_case.add_api_stub(stub)

        suite = HybridTestSuite(name="Test Suite")
        suite.add_test_case(test_case)

        code = generator.generate_test_file(suite)
        assert "api_client" in code

    def test_generate_test_with_assertions(self):
        generator = PythonHybridTestGenerator()
        test_case = HybridTestCase(name="TestAssertions")
        test_case.add_assertion(TestAssertion(type=AssertionType.ELEMENT_VISIBLE, target=".btn"))
        test_case.add_assertion(
            TestAssertion(type=AssertionType.TEXT_CONTENT, target=".msg", expected_value="Success"),
        )

        suite = HybridTestSuite(name="Test Suite")
        suite.add_test_case(test_case)

        code = generator.generate_test_file(suite)
        assert "assert" in code

    def test_to_snake_case(self):
        generator = PythonHybridTestGenerator()
        assert generator._to_snake_case("TestLogin") == "test_login"
        assert generator._to_snake_case("userRegistration") == "user_registration"
        assert generator._to_snake_case("test") == "test"


class TestTypeScriptHybridTestGenerator:
    def test_generator_initialization(self):
        generator = TypeScriptHybridTestGenerator()
        assert generator.use_jest is True

    def test_generate_imports(self):
        generator = TypeScriptHybridTestGenerator()
        imports = generator._generate_imports()
        assert "@jest/globals" in imports
        assert "puppeteer" in imports

    def test_generate_describe_block(self):
        generator = TypeScriptHybridTestGenerator()
        suite = HybridTestSuite(name="UI Tests")
        code = generator._generate_describe_block(suite)
        assert "describe" in code
        assert "UI Tests" in code
        assert "beforeEach" in code
        assert "afterEach" in code

    def test_generate_typescript_test_case(self):
        generator = TypeScriptHybridTestGenerator()
        test_case = HybridTestCase(name="Simple Test")
        test_case.add_ui_action(UIAction(type=UIActionType.CLICK, selector=".btn"))

        suite = HybridTestSuite(name="Test Suite")
        suite.add_test_case(test_case)

        code = generator.generate_test_file(suite)
        assert "it('Simple Test'" in code
        assert "click" in code

    def test_generate_mock_route(self):
        generator = TypeScriptHybridTestGenerator()
        stub = APIStub(method=HTTPMethod.GET, path="/api/users", response=MockResponse(status_code=200))
        mocks = generator._generate_mock_route(stub)
        assert any("route" in line for line in mocks)


class TestHybridTestGenerator:
    def test_generator_initialization(self):
        generator = HybridTestGenerator()
        assert generator.py_generator is not None
        assert generator.ts_generator is not None

    def test_generate_python_tests(self):
        generator = HybridTestGenerator()
        suite = HybridTestSuite(name="Python Tests")
        test_case = HybridTestCase(name="TestFlow")
        suite.add_test_case(test_case)

        code = generator.generate_python_tests(suite)
        assert "pytest" in code
        assert "@pytest.fixture" in code

    def test_generate_typescript_tests(self):
        generator = HybridTestGenerator()
        suite = HybridTestSuite(name="TypeScript Tests")
        test_case = HybridTestCase(name="TestFlow")
        suite.add_test_case(test_case)

        code = generator.generate_typescript_tests(suite)
        assert "jest" in code or "describe" in code

    def test_generate_tests_python(self):
        generator = HybridTestGenerator()
        suite = HybridTestSuite(name="Tests")
        test_case = HybridTestCase(name="TestExample")
        suite.add_test_case(test_case)

        code = generator.generate_tests(suite, language="python")
        assert "pytest" in code or "import" in code

    def test_generate_tests_typescript(self):
        generator = HybridTestGenerator()
        suite = HybridTestSuite(name="Tests")
        test_case = HybridTestCase(name="TestExample")
        suite.add_test_case(test_case)

        code = generator.generate_tests(suite, language="typescript")
        assert "jest" in code or "describe" in code

    def test_unsupported_language(self):
        generator = HybridTestGenerator()
        suite = HybridTestSuite(name="Tests")
        with pytest.raises(ValueError):
            generator.generate_tests(suite, language="go")


class TestComplexScenarios:
    def test_login_flow_scenario(self):
        suite = HybridTestSuite(name="Login Tests", base_url="http://localhost:3000")

        test_case = HybridTestCase(name="TestSuccessfulLogin", description="User successfully logs in")

        api_response = {"token": "abc123", "user_id": 1}
        stub = APIStub(
            method=HTTPMethod.POST,
            path="/api/login",
            request_body={"email": "test@example.com", "password": "password"},
            response=MockResponse(status_code=200, body=api_response),
        )
        test_case.add_api_stub(stub)

        test_case.add_ui_action(UIAction(type=UIActionType.NAVIGATE, selector="", value="http://localhost:3000/login"))
        test_case.add_ui_action(UIAction(type=UIActionType.TYPE, selector="input#email", value="test@example.com"))
        test_case.add_ui_action(UIAction(type=UIActionType.TYPE, selector="input#password", value="password"))
        test_case.add_ui_action(UIAction(type=UIActionType.CLICK, selector=".login-btn"))

        test_case.add_assertion(TestAssertion(type=AssertionType.API_CALLED, target="post"))
        test_case.add_assertion(TestAssertion(type=AssertionType.ELEMENT_VISIBLE, target=".dashboard"))

        suite.add_test_case(test_case)

        assert suite.test_count() == 1
        assert len(test_case.ui_actions) == 4
        assert len(test_case.api_stubs) == 1

    def test_form_submission_scenario(self):
        suite = HybridTestSuite(name="Form Tests")

        test_case = HybridTestCase(name="TestFormSubmission", description="Submit form with validation")
        test_case.setup_code = "setup_test_data()"

        stub = APIStub(
            method=HTTPMethod.POST,
            path="/api/submit",
            response=MockResponse(status_code=201, body={"success": True, "id": 123}),
        )
        test_case.add_api_stub(stub)

        test_case.add_ui_action(UIAction(type=UIActionType.TYPE, selector="input#name", value="John Doe"))
        test_case.add_ui_action(UIAction(type=UIActionType.SELECT, selector="select#country", value="US"))
        test_case.add_ui_action(UIAction(type=UIActionType.CLICK, selector="button#submit"))
        test_case.add_ui_action(UIAction(type=UIActionType.WAIT, selector="", wait_time_ms=2000))

        test_case.add_assertion(TestAssertion(type=AssertionType.ELEMENT_VISIBLE, target=".confirmation"))
        test_case.add_assertion(
            TestAssertion(type=AssertionType.TEXT_CONTENT, target=".message", expected_value="submitted"),
        )

        test_case.teardown_code = "cleanup_test_data()"

        suite.add_test_case(test_case)

        generator = HybridTestGenerator()
        python_code = generator.generate_python_tests(suite)

        assert "setup_test_data" in python_code
        assert "cleanup_test_data" in python_code

    def test_multiple_api_calls_scenario(self):
        suite = HybridTestSuite(name="Multi-API Tests")

        test_case = HybridTestCase(name="TestMultipleAPICalls")

        stub1 = APIStub(
            method=HTTPMethod.GET,
            path="/api/user/1",
            response=MockResponse(status_code=200, body={"id": 1, "name": "John"}),
        )
        stub2 = APIStub(
            method=HTTPMethod.GET,
            path="/api/user/1/posts",
            response=MockResponse(status_code=200, body={"posts": [{"id": 1, "title": "Post 1"}]}),
        )
        stub3 = APIStub(
            method=HTTPMethod.POST,
            path="/api/user/1/posts",
            response=MockResponse(status_code=201, body={"id": 2, "title": "New Post"}),
        )

        test_case.add_api_stub(stub1)
        test_case.add_api_stub(stub2)
        test_case.add_api_stub(stub3)

        test_case.add_ui_action(UIAction(type=UIActionType.NAVIGATE, selector="", value="/profile/1"))
        test_case.add_ui_action(UIAction(type=UIActionType.CLICK, selector=".new-post-btn"))
        test_case.add_ui_action(UIAction(type=UIActionType.TYPE, selector="input#title", value="New Post"))
        test_case.add_ui_action(UIAction(type=UIActionType.CLICK, selector=".publish-btn"))

        suite.add_test_case(test_case)

        assert len(test_case.api_stubs) == 3
        assert len(test_case.ui_actions) == 4

        generator = HybridTestGenerator()
        code = generator.generate_python_tests(suite)
        assert "api_client" in code
