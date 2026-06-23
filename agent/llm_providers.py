"""
Custom LLM provider implementations to replace langchain integrations.
Wraps OpenAI, Anthropic, Groq, and Azure APIs directly.
"""

import json
import os
from typing import Any, Dict, List, Optional
from agent.messages import AIMessage
from agent.tools import Tool


class LLMBase:
    """Base class for LLM providers."""
    
    def __init__(self, model: str, temperature: float = 0.7, max_tokens: int = 4096, api_key: Optional[str] = None):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.api_key = api_key
        self.tools = []
    
    def bind_tools(self, tools: List[Tool]) -> "LLMBase":
        """Bind tools to the LLM instance."""
        self.tools = tools
        return self
    
    def invoke(self, messages: List[Any]) -> AIMessage:
        """Invoke the LLM. Must be implemented by subclass."""
        raise NotImplementedError


class ChatOpenAI(LLMBase):
    """OpenAI ChatGPT wrapper."""
    
    def __init__(self, model: str, temperature: float = 0.7, max_tokens: int = 4096, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(model, temperature, max_tokens, api_key)
        self.base_url = base_url or "https://api.openai.com/v1"
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
    
    def invoke(self, messages: List[Any]) -> AIMessage:
        """Call OpenAI API."""
        try:
            import openai
            
            client = openai.OpenAI(api_key=self.api_key, base_url=self.base_url)
            
            formatted_messages = []
            for msg in messages:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
            
            tools_param = None
            if self.tools:
                tools_param = [tool.to_json_schema() for tool in self.tools]
            
            api_kwargs = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": self.temperature,
            }
            if tools_param:
                api_kwargs["tools"] = tools_param
                api_kwargs["tool_choice"] = "auto"
            if self.max_tokens:
                api_kwargs["max_tokens"] = self.max_tokens
            
            response = client.chat.completions.create(**api_kwargs)
            
            content = response.choices[0].message.content or ""
            tool_calls = []
            
            # Parse tool calls if present
            if hasattr(response.choices[0].message, 'tool_calls') and response.choices[0].message.tool_calls:
                for tc in response.choices[0].message.tool_calls:
                    tool_calls.append({
                        "id": tc.id,
                        "name": tc.function.name,
                        "args": json.loads(tc.function.arguments)
                    })
            
            return AIMessage(content=content, tool_calls=tool_calls)
        
        except Exception as e:
            return AIMessage(content=f"Error calling OpenAI: {str(e)}")


class ChatAnthropic(LLMBase):
    """Anthropic Claude wrapper."""
    
    def __init__(self, model: str, temperature: float = 0.7, max_tokens: int = 4096, api_key: Optional[str] = None):
        super().__init__(model, temperature, max_tokens, api_key)
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
    
    def invoke(self, messages: List[Any]) -> AIMessage:
        """Call Anthropic API."""
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=self.api_key)
            
            formatted_messages = []
            system_prompt = None
            
            for msg in messages:
                if msg.role == "system":
                    system_prompt = msg.content
                else:
                    formatted_messages.append({
                        "role": msg.role,
                        "content": msg.content
                    })
            
            tools_param = None
            if self.tools:
                tools_param = [
                    {
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": {
                            "type": "object",
                            "properties": tool.parameters,
                            "required": list(tool.parameters.keys())
                        }
                    }
                    for tool in self.tools
                ]
            
            api_kwargs = {
                "model": self.model,
                "messages": formatted_messages,
                "system": system_prompt,
                "temperature": self.temperature,
            }
            if tools_param:
                api_kwargs["tools"] = tools_param
            if self.max_tokens:
                api_kwargs["max_tokens"] = self.max_tokens
            
            response = client.messages.create(**api_kwargs)
            
            content = ""
            tool_calls = []
            
            for block in response.content:
                if hasattr(block, 'text'):
                    content += block.text
                elif block.type == "tool_use":
                    tool_calls.append({
                        "id": block.id,
                        "name": block.name,
                        "args": block.input
                    })
            
            return AIMessage(content=content, tool_calls=tool_calls)
        
        except Exception as e:
            return AIMessage(content=f"Error calling Anthropic: {str(e)}")


class ChatGroq(LLMBase):
    """Groq API wrapper."""
    
    def __init__(self, model: str, temperature: float = 0.7, max_tokens: int = 4096, api_key: Optional[str] = None):
        super().__init__(model, temperature, max_tokens, api_key)
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
    
    def invoke(self, messages: List[Any]) -> AIMessage:
        """Call Groq API."""
        try:
            from groq import Groq
            
            client = Groq(api_key=self.api_key)
            
            formatted_messages = []
            for msg in messages:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
            
            tools_param = None
            if self.tools:
                tools_param = [tool.to_json_schema() for tool in self.tools]
            
            api_kwargs = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": self.temperature,
            }
            if tools_param:
                api_kwargs["tools"] = tools_param
                api_kwargs["tool_choice"] = "auto"
            if self.max_tokens:
                api_kwargs["max_tokens"] = self.max_tokens
            
            response = client.chat.completions.create(**api_kwargs)
            
            content = response.choices[0].message.content or ""
            tool_calls = []
            
            # Parse tool calls if present
            if hasattr(response.choices[0].message, 'tool_calls') and response.choices[0].message.tool_calls:
                for tc in response.choices[0].message.tool_calls:
                    tool_calls.append({
                        "id": tc.id,
                        "name": tc.function.name,
                        "args": json.loads(tc.function.arguments)
                    })
            
            return AIMessage(content=content, tool_calls=tool_calls)
        
        except Exception as e:
            return AIMessage(content=f"Error calling Groq: {str(e)}")


class AzureChatOpenAI(LLMBase):
    """Azure OpenAI wrapper."""
    
    def __init__(self, model: str, temperature: float = 0.7, max_tokens: int = 4096, 
                 openai_api_key: Optional[str] = None, azure_endpoint: Optional[str] = None,
                 api_version: str = "2024-02-15-preview"):
        super().__init__(model, temperature, max_tokens, openai_api_key)
        self.azure_endpoint = azure_endpoint or os.getenv("AZURE_ENDPOINT")
        self.api_version = api_version
        self.api_key = openai_api_key or os.getenv("AZURE_OPENAI_API_KEY")
    
    def invoke(self, messages: List[Any]) -> AIMessage:
        """Call Azure OpenAI API."""
        try:
            from openai import AzureOpenAI
            
            client = AzureOpenAI(
                api_key=self.api_key,
                api_version=self.api_version,
                azure_endpoint=self.azure_endpoint
            )
            
            formatted_messages = []
            for msg in messages:
                msg_dict = {
                    "role": msg.role,
                    "content": msg.content
                }
                if msg.role == "assistant" and hasattr(msg, 'tool_calls') and msg.tool_calls:
                    msg_dict["tool_calls"] = [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["args"])
                            }
                        }
                        for tc in msg.tool_calls
                    ]
                if msg.role == "tool" and hasattr(msg, 'tool_call_id'):
                    msg_dict["tool_call_id"] = msg.tool_call_id
                formatted_messages.append(msg_dict)
            
            tools_param = None
            if self.tools:
                tools_param = [tool.to_json_schema() for tool in self.tools]
            
            api_kwargs = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": self.temperature,
            }
            if tools_param:
                api_kwargs["tools"] = tools_param
                api_kwargs["tool_choice"] = "auto"
            if self.max_tokens:
                api_kwargs["max_tokens"] = self.max_tokens
            
            response = client.chat.completions.create(**api_kwargs)
            
            content = response.choices[0].message.content or ""
            tool_calls = []
            
            # Parse tool calls if present
            if hasattr(response.choices[0].message, 'tool_calls') and response.choices[0].message.tool_calls:
                for tc in response.choices[0].message.tool_calls:
                    tool_calls.append({
                        "id": tc.id,
                        "name": tc.function.name,
                        "args": json.loads(tc.function.arguments)
                    })
            
            return AIMessage(content=content, tool_calls=tool_calls)
        
        except Exception as e:
            return AIMessage(content=f"Error calling Azure OpenAI: {str(e)}")


def _python_type_to_gemini_schema_type(type_str: str):
    """Map Python/annotation type strings to Gemini JSON schema types."""
    from google.genai import types

    normalized = type_str.lower().replace("typing.", "")
    if "int" in normalized:
        return types.Type.INTEGER
    if "float" in normalized or "number" in normalized:
        return types.Type.NUMBER
    if "bool" in normalized:
        return types.Type.BOOLEAN
    return types.Type.STRING


def _tool_to_gemini_declaration(tool: Tool):
    """Convert a Tool instance to a Gemini FunctionDeclaration."""
    from google.genai import types

    properties = {}
    for param_name, param_info in tool.parameters.items():
        properties[param_name] = types.Schema(
            type=_python_type_to_gemini_schema_type(param_info.get("type", "string")),
            description=param_info.get("description", param_name),
        )

    return types.FunctionDeclaration(
        name=tool.name,
        description=tool.description,
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties=properties,
            required=list(tool.parameters.keys()),
        ),
    )


class ChatGoogleGemini(LLMBase):
    """Google Gemini API wrapper with function calling support."""

    def __init__(
        self,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        api_key: Optional[str] = None,
    ):
        super().__init__(model, temperature, max_tokens, api_key)
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def invoke(self, messages: List[Any]) -> AIMessage:
        """Call Gemini API with tool-use support."""
        import time

        last_error = None
        for attempt in range(4):
            result = self._invoke_once(messages)
            if not result.content.startswith("Error calling Gemini:"):
                return result
            last_error = result.content
            if "429" in result.content or "RESOURCE_EXHAUSTED" in result.content or "503" in result.content:
                wait = 15 * (attempt + 1)
                time.sleep(wait)
                continue
            return result
        return AIMessage(content=last_error or "Error calling Gemini: max retries exceeded")

    def _invoke_once(self, messages: List[Any]) -> AIMessage:
        """Single Gemini API call."""
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.api_key)

            system_instruction = None
            contents = []

            for msg in messages:
                if msg.role == "system":
                    system_instruction = msg.content
                    continue

                if msg.role == "user":
                    contents.append(
                        types.Content(role="user", parts=[types.Part(text=msg.content)])
                    )
                elif msg.role == "assistant":
                    if getattr(msg, "gemini_content", None) is not None:
                        contents.append(msg.gemini_content)
                    else:
                        parts = []
                        if msg.content:
                            parts.append(types.Part(text=msg.content))
                        for tc in getattr(msg, "tool_calls", []) or []:
                            part_kwargs = {
                                "function_call": types.FunctionCall(
                                    name=tc["name"],
                                    args=tc["args"],
                                )
                            }
                            if tc.get("thought_signature"):
                                part_kwargs["thought_signature"] = tc["thought_signature"]
                            parts.append(types.Part(**part_kwargs))
                        if parts:
                            contents.append(types.Content(role="model", parts=parts))
                elif msg.role == "tool":
                    fn_name = getattr(msg, "name", None) or "tool_result"
                    contents.append(
                        types.Content(
                            role="user",
                            parts=[
                                types.Part(
                                    function_response=types.FunctionResponse(
                                        name=fn_name,
                                        response={"result": msg.content},
                                    )
                                )
                            ],
                        )
                    )

            tools_config = None
            if self.tools:
                declarations = [_tool_to_gemini_declaration(tool) for tool in self.tools]
                tools_config = [types.Tool(function_declarations=declarations)]

            config_kwargs = {
                "temperature": self.temperature,
                "system_instruction": system_instruction,
            }
            if tools_config:
                config_kwargs["tools"] = tools_config
            if self.max_tokens:
                config_kwargs["max_output_tokens"] = self.max_tokens

            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(**config_kwargs),
            )

            content = ""
            tool_calls = []
            gemini_content = None

            if response.candidates:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    gemini_content = candidate.content
                    for part in candidate.content.parts:
                        if getattr(part, "text", None):
                            content += part.text
                        if getattr(part, "function_call", None) and part.function_call.name:
                            fc = part.function_call
                            tool_calls.append(
                                {
                                    "id": f"call_{fc.name}_{len(tool_calls)}",
                                    "name": fc.name,
                                    "args": dict(fc.args) if fc.args else {},
                                    "thought_signature": getattr(part, "thought_signature", None),
                                }
                            )

            return AIMessage(content=content, tool_calls=tool_calls, gemini_content=gemini_content)

        except Exception as e:
            return AIMessage(content=f"Error calling Gemini: {str(e)}")
