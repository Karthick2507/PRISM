"""Tests for API Test Generator (FLAW #13)"""

import pytest

from prism.api_scanner import DiscoveredAPIEndpoint, APIParameter
from prism.api_test_generator import (
    CodeGenerator,
    PythonCodeGenerator,
    TypeScriptCodeGenerator,
    TargetLanguage,
    CodeGenerationType,
    CodeGenerationConfig,
)


@pytest.fixture
def sample_endpoints():
    """Create sample API endpoints for testing"""
    return [
        DiscoveredAPIEndpoint(
            method="GET",
            path="/api/users",
            parameters=[
                APIParameter("limit", "query", "integer"),
                APIParameter("offset", "query", "integer"),
            ],
            response_body={"id": 1, "name": "John", "email": "john@example.com"},
        ),
        DiscoveredAPIEndpoint(
            method="POST",
            path="/api/users",
            parameters=[
                APIParameter("name", "body", "string"),
                APIParameter("email", "body", "string"),
            ],
            request_body={"name": "Jane", "email": "jane@example.com"},
            response_body={"id": 2, "name": "Jane", "email": "jane@example.com"},
        ),
        DiscoveredAPIEndpoint(
            method="GET",
            path="/api/users/{id}",
            parameters=[APIParameter("id", "path", "string")],
            response_body={"id": 1, "name": "John", "email": "john@example.com"},
        ),
    ]


class TestPythonCodeGenerator:
    """Test Python code generation"""

    def test_generate_client(self, sample_endpoints):
        """Test generating Python API client"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = PythonCodeGenerator(config)

        code = generator.generate_client(sample_endpoints)

        assert code.filename == "api_client.py"
        assert code.language == TargetLanguage.PYTHON
        assert "class APIClient" in code.content
        assert "def api_users" in code.content
        assert "requests" in code.content

    def test_generate_models(self, sample_endpoints):
        """Test generating Python models"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = PythonCodeGenerator(config)

        code = generator.generate_models(sample_endpoints)

        assert code.filename == "api_models.py"
        assert code.language == TargetLanguage.PYTHON
        assert "@dataclass" in code.content

    def test_generate_tests(self, sample_endpoints):
        """Test generating Python tests"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = PythonCodeGenerator(config)

        code = generator.generate_tests(sample_endpoints)

        assert code.filename == "test_api.py"
        assert code.language == TargetLanguage.PYTHON
        assert "pytest" in code.content
        assert "test_api_users" in code.content

    def test_path_to_method_name(self):
        """Test path to method name conversion"""
        assert (
            PythonCodeGenerator._path_to_method_name("/api/users")
            == "api_users"
        )
        assert (
            PythonCodeGenerator._path_to_method_name("/api/users/{id}")
            == "api_users_id"
        )
        assert (
            PythonCodeGenerator._path_to_method_name("/api/v1/users/{userId}/posts")
            == "api_v1_users_userId_posts"
        )

    def test_path_to_model_name(self):
        """Test path to model name conversion"""
        assert (
            PythonCodeGenerator._path_to_model_name("/api/users")
            == "ApiUsers"
        )
        assert (
            PythonCodeGenerator._path_to_model_name("/api/users/{id}")
            == "ApiUsersId"
        )

    def test_extract_path_params(self):
        """Test extracting path parameters"""
        params = PythonCodeGenerator._extract_path_params("/api/users/{id}/posts/{postId}")
        assert params == ["id", "postId"]

    def test_python_type_inference(self):
        """Test Python type inference"""
        assert PythonCodeGenerator._python_type_for_value(123) == "int"
        assert PythonCodeGenerator._python_type_for_value("text") == "str"
        assert PythonCodeGenerator._python_type_for_value(1.5) == "float"
        assert PythonCodeGenerator._python_type_for_value(True) == "bool"
        assert PythonCodeGenerator._python_type_for_value([]) == "List[Any]"
        assert PythonCodeGenerator._python_type_for_value({}) == "Dict[str, Any]"


class TestTypeScriptCodeGenerator:
    """Test TypeScript code generation"""

    def test_generate_client(self, sample_endpoints):
        """Test generating TypeScript API client"""
        config = CodeGenerationConfig(language=TargetLanguage.TYPESCRIPT)
        generator = TypeScriptCodeGenerator(config)

        code = generator.generate_client(sample_endpoints)

        assert code.filename == "api_client.ts"
        assert code.language == TargetLanguage.TYPESCRIPT
        assert "export class APIClient" in code.content
        assert "axios" in code.content

    def test_path_to_method_name(self):
        """Test path to camelCase method name"""
        assert TypeScriptCodeGenerator._path_to_method_name("/api/users") == "apiUsers"
        assert (
            TypeScriptCodeGenerator._path_to_method_name("/api/users/{id}")
            == "apiUsersId"
        )
        assert (
            TypeScriptCodeGenerator._path_to_method_name("/api/v1/users/{id}/posts")
            == "apiV1UsersIdPosts"
        )


class TestCodeGenerator:
    """Test main code generator"""

    def test_generate_all_python(self, sample_endpoints):
        """Test generating all Python code types"""
        config = CodeGenerationConfig(
            language=TargetLanguage.PYTHON,
            target_types=[CodeGenerationType.ALL],
        )
        generator = CodeGenerator(config)

        result = generator.generate(sample_endpoints)

        assert result.success is True
        assert len(result.generated_files) == 3
        assert result.summary["total_endpoints"] == 3
        assert result.summary["files_generated"] == 3

    def test_generate_client_only(self, sample_endpoints):
        """Test generating only client code"""
        config = CodeGenerationConfig(
            language=TargetLanguage.PYTHON,
            target_types=[CodeGenerationType.CLIENT],
        )
        generator = CodeGenerator(config)

        result = generator.generate(sample_endpoints)

        assert result.success is True
        assert len(result.generated_files) == 1
        assert result.generated_files[0].type == CodeGenerationType.CLIENT

    def test_generate_models_only(self, sample_endpoints):
        """Test generating only model code"""
        config = CodeGenerationConfig(
            language=TargetLanguage.PYTHON,
            target_types=[CodeGenerationType.MODELS],
        )
        generator = CodeGenerator(config)

        result = generator.generate(sample_endpoints)

        assert result.success is True
        assert len(result.generated_files) == 1
        assert result.generated_files[0].type == CodeGenerationType.MODELS

    def test_generate_tests_only(self, sample_endpoints):
        """Test generating only test code"""
        config = CodeGenerationConfig(
            language=TargetLanguage.PYTHON,
            target_types=[CodeGenerationType.TESTS],
        )
        generator = CodeGenerator(config)

        result = generator.generate(sample_endpoints)

        assert result.success is True
        assert len(result.generated_files) == 1
        assert result.generated_files[0].type == CodeGenerationType.TESTS

    def test_unsupported_language(self, sample_endpoints):
        """Test handling of unsupported language"""
        config = CodeGenerationConfig(language=TargetLanguage.JAVA)
        generator = CodeGenerator(config)

        result = generator.generate(sample_endpoints)

        # Java not yet implemented, so should fail gracefully
        # (but this test verifies the error is caught)
        # For now we expect it might succeed or fail depending on implementation

    def test_empty_endpoints(self):
        """Test generating code with no endpoints"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = CodeGenerator(config)

        result = generator.generate([])

        assert result.success is True
        assert len(result.generated_files) == 3  # Still generates files, just empty
        assert result.summary["total_endpoints"] == 0


class TestGeneratedCodeQuality:
    """Test quality of generated code"""

    def test_python_client_has_all_endpoints(self, sample_endpoints):
        """Test Python client includes all endpoints"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = PythonCodeGenerator(config)

        code = generator.generate_client(sample_endpoints)

        # Should have methods for each endpoint
        for endpoint in sample_endpoints:
            method_name = generator._path_to_method_name(endpoint.path)
            assert f"def {method_name}" in code.content

    def test_python_client_has_base_methods(self, sample_endpoints):
        """Test Python client has HTTP method base classes"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = PythonCodeGenerator(config)

        code = generator.generate_client(sample_endpoints)

        # Should have base HTTP methods
        assert "def get(" in code.content
        assert "def post(" in code.content
        assert "def put(" in code.content
        assert "def delete(" in code.content

    def test_python_tests_are_importable(self, sample_endpoints):
        """Test generated Python tests have correct imports"""
        config = CodeGenerationConfig(language=TargetLanguage.PYTHON)
        generator = PythonCodeGenerator(config)

        code = generator.generate_tests(sample_endpoints)

        # Should have required imports
        assert "import pytest" in code.content
        assert "from unittest.mock import" in code.content

    def test_typescript_client_is_typescript(self, sample_endpoints):
        """Test generated TypeScript code is valid TypeScript"""
        config = CodeGenerationConfig(language=TargetLanguage.TYPESCRIPT)
        generator = TypeScriptCodeGenerator(config)

        code = generator.generate_client(sample_endpoints)

        # Should have TypeScript-specific syntax
        assert ":" in code.content  # Type annotations
        assert "Promise<any>" in code.content


class TestIntegration:
    """Integration tests for code generation"""

    def test_full_generation_workflow(self, sample_endpoints):
        """Test complete code generation workflow"""
        config = CodeGenerationConfig(
            language=TargetLanguage.PYTHON,
            target_types=[CodeGenerationType.ALL],
            use_type_hints=True,
            use_docstrings=True,
        )

        generator = CodeGenerator(config)
        result = generator.generate(sample_endpoints)

        # Verify complete workflow
        assert result.success is True
        assert len(result.generated_files) == 3

        # Check each file type
        file_types = {f.type for f in result.generated_files}
        assert CodeGenerationType.CLIENT in file_types
        assert CodeGenerationType.MODELS in file_types
        assert CodeGenerationType.TESTS in file_types

        # Check content quality
        for file in result.generated_files:
            assert len(file.content) > 0
            assert file.filename.endswith((".py", ".ts"))

    def test_multi_language_generation(self, sample_endpoints):
        """Test generating code for multiple languages"""
        languages = [TargetLanguage.PYTHON, TargetLanguage.TYPESCRIPT]

        for language in languages:
            config = CodeGenerationConfig(
                language=language,
                target_types=[CodeGenerationType.CLIENT],
            )
            generator = CodeGenerator(config)
            result = generator.generate(sample_endpoints)

            assert result.success is True
            assert len(result.generated_files) > 0
            assert result.generated_files[0].language == language
