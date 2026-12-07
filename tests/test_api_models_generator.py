"""Tests for API Models Generator (FLAW #14)"""

import pytest

from prism.api_scanner import DiscoveredAPIEndpoint, APIParameter
from prism.api_models_generator import (
    ModelsGenerator,
    ModelAnalyzer,
    PythonModelGenerator,
    TypeScriptModelGenerator,
)


@pytest.fixture
def sample_endpoints():
    """Create sample API endpoints"""
    return [
        DiscoveredAPIEndpoint(
            method="POST",
            path="/api/users",
            request_body={"name": "John", "email": "john@example.com", "age": 30},
            response_body={"id": 1, "name": "John", "email": "john@example.com"},
        ),
        DiscoveredAPIEndpoint(
            method="GET",
            path="/api/users/{id}",
            response_body={"id": 1, "name": "John", "email": "john@example.com"},
        ),
    ]


class TestModelAnalyzer:
    """Test model analysis"""

    def test_extract_models_from_endpoints(self, sample_endpoints):
        """Test extracting models from endpoints"""
        models = ModelAnalyzer.extract_models_from_endpoints(sample_endpoints)

        assert len(models) > 0
        # Should have request and response models
        assert any("Request" in name for name in models.keys())
        assert any("Response" in name for name in models.keys())

    def test_get_model_name(self):
        """Test model name generation"""
        name = ModelAnalyzer._get_model_name("/api/users", "Request")
        assert name == "ApiUsersRequest"

        name = ModelAnalyzer._get_model_name("/api/users/{id}", "Response")
        assert name == "ApiUsersIdResponse"

    def test_infer_type_basic(self):
        """Test type inference"""
        assert ModelAnalyzer._infer_type("text") == "str"
        assert ModelAnalyzer._infer_type(123) == "int"
        assert ModelAnalyzer._infer_type(1.5) == "float"
        assert ModelAnalyzer._infer_type(True) == "bool"

    def test_infer_type_collection(self):
        """Test type inference for collections"""
        assert ModelAnalyzer._infer_type([]) == "List[Any]"
        assert ModelAnalyzer._infer_type({}) == "Dict[str, Any]"
        assert ModelAnalyzer._infer_type([{"id": 1}]) == "List[Dict[str, Any]]"


class TestPythonModelGenerator:
    """Test Python model generation"""

    def test_generate_dataclass_model(self, sample_endpoints):
        """Test generating dataclass model"""
        models = ModelAnalyzer.extract_models_from_endpoints(sample_endpoints)
        model = list(models.values())[0]

        generated = PythonModelGenerator.generate_dataclass_model(model)

        assert generated.language == "python"
        assert "@dataclass" in generated.content
        assert "class " in generated.content
        assert "from dataclasses import dataclass" in generated.content

    def test_generate_pydantic_model(self, sample_endpoints):
        """Test generating Pydantic model"""
        models = ModelAnalyzer.extract_models_from_endpoints(sample_endpoints)
        model = list(models.values())[0]

        generated = PythonModelGenerator.generate_pydantic_model(model)

        assert generated.language == "python"
        assert "BaseModel" in generated.content
        assert "from pydantic import BaseModel" in generated.content

    def test_model_has_fields(self, sample_endpoints):
        """Test that generated models have fields"""
        models = ModelAnalyzer.extract_models_from_endpoints(sample_endpoints)

        for model in models.values():
            assert len(model.fields) > 0
            for field in model.fields:
                assert field.name is not None
                assert field.type_name is not None


class TestTypeScriptModelGenerator:
    """Test TypeScript model generation"""

    def test_generate_interface_model(self, sample_endpoints):
        """Test generating TypeScript interface"""
        models = ModelAnalyzer.extract_models_from_endpoints(sample_endpoints)
        model = list(models.values())[0]

        generated = TypeScriptModelGenerator.generate_interface_model(model)

        assert generated.language == "typescript"
        assert "export interface" in generated.content
        assert "{" in generated.content
        assert "}" in generated.content

    def test_generate_class_model(self, sample_endpoints):
        """Test generating TypeScript class"""
        models = ModelAnalyzer.extract_models_from_endpoints(sample_endpoints)
        model = list(models.values())[0]

        generated = TypeScriptModelGenerator.generate_class_model(model)

        assert generated.language == "typescript"
        assert "export class" in generated.content
        assert "constructor" in generated.content


class TestModelsGenerator:
    """Test main models generator"""

    def test_generate_python_models(self, sample_endpoints):
        """Test generating Python models"""
        generator = ModelsGenerator(language="python", use_pydantic=True)
        result = generator.generate(sample_endpoints)

        assert result.success is True
        assert len(result.models) > 0
        assert all(m.language == "python" for m in result.models)

    def test_generate_typescript_models(self, sample_endpoints):
        """Test generating TypeScript models"""
        generator = ModelsGenerator(language="typescript")
        result = generator.generate(sample_endpoints)

        assert result.success is True
        assert len(result.models) > 0
        assert all(m.language == "typescript" for m in result.models)

    def test_generate_dataclass_vs_pydantic(self, sample_endpoints):
        """Test dataclass vs Pydantic generation"""
        # Dataclass version
        generator = ModelsGenerator(language="python", use_pydantic=False)
        result1 = generator.generate(sample_endpoints)

        # Pydantic version
        generator = ModelsGenerator(language="python", use_pydantic=True)
        result2 = generator.generate(sample_endpoints)

        assert result1.success is True
        assert result2.success is True
        # Different content
        assert result1.models[0].content != result2.models[0].content

    def test_model_summary(self, sample_endpoints):
        """Test generation summary"""
        generator = ModelsGenerator(language="python")
        result = generator.generate(sample_endpoints)

        assert "total_models" in result.summary
        assert "request_models" in result.summary
        assert "response_models" in result.summary
        assert result.summary["language"] == "python"


class TestModelGeneration:
    """Test complete model generation workflow"""

    def test_full_workflow_python(self, sample_endpoints):
        """Test full Python model generation workflow"""
        generator = ModelsGenerator(language="python", use_pydantic=True)
        result = generator.generate(sample_endpoints)

        # Verify success
        assert result.success is True
        assert len(result.models) > 0

        # Verify model content
        for model in result.models:
            assert len(model.content) > 0
            assert model.model_name is not None

    def test_full_workflow_typescript(self, sample_endpoints):
        """Test full TypeScript model generation workflow"""
        generator = ModelsGenerator(language="typescript")
        result = generator.generate(sample_endpoints)

        # Verify success
        assert result.success is True
        assert len(result.models) > 0

        # Verify model content
        for model in result.models:
            assert len(model.content) > 0
            assert "export interface" in model.content or "export class" in model.content

    def test_empty_endpoints(self):
        """Test with empty endpoints"""
        generator = ModelsGenerator(language="python")
        result = generator.generate([])

        assert result.success is True
        assert len(result.models) == 0

    def test_model_dependencies(self, sample_endpoints):
        """Test model dependencies are listed"""
        generator = ModelsGenerator(language="python")
        result = generator.generate(sample_endpoints)

        for model in result.models:
            assert len(model.dependencies) > 0
            # Should have imports
            assert any("import" in dep for dep in model.dependencies)
