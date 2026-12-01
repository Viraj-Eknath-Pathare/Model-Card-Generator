try:
    from pydantic import BaseModel, Field  # pyright: ignore[reportMissingImports]
except ImportError:
    from typing import Any

    class _Missing:
        pass

    MISSING = _Missing()

    def Field(default: Any = MISSING, default_factory=None, **kwargs):
        return {
            "default": default,
            "default_factory": default_factory,
            "description": kwargs.get("description"),
        }

    class BaseModel:
        def __init__(self, **kwargs):
            annotations = getattr(type(self), "__annotations__", {})
            for name, annotation in annotations.items():
                if name in kwargs:
                    value = kwargs[name]
                else:
                    field = getattr(type(self), name, MISSING)
                    if isinstance(field, dict):
                        if field["default_factory"] is not None:
                            value = field["default_factory"]()
                        elif field["default"] is not MISSING:
                            value = field["default"]
                        else:
                            raise TypeError(f"missing required field: {name}")
                    elif field is not MISSING:
                        value = field
                    else:
                        raise TypeError(f"missing required field: {name}")

                origin = getattr(annotation, "__origin__", None)
                if origin is list and isinstance(value, list):
                    item_type = getattr(annotation, "__args__", ())[0]
                    value = [item_type(item) if isinstance(item, dict) else item for item in value]
                setattr(self, name, value)

        def dict(self):
            return self.__dict__.copy()

from typing import List, Optional


class Metric(BaseModel):
    name: str
    value: str
    source: Optional[str] = None


class ModelCard(BaseModel):
    model_details: str = Field(description="Architecture, parameter count, training data")
    intended_use: str = Field(description="Primary use cases and target users")
    limitations: List[str] = Field(default_factory=list)
    ethical_considerations: List[str] = Field(default_factory=list)
    metrics: List[Metric] = Field(default_factory=list)
    unsupported_claims: List[str] = Field(default_factory=list)


class Datasheet(BaseModel):
    motivation: str
    composition: str
    collection_process: str
    uses: str
    limitations: str