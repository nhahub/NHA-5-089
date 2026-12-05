import os
import json

from dotenv import load_dotenv
from groq import Groq


load_dotenv()


class LLMService:
    
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        self.model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

        if not self.api_key:
            raise ValueError("GROQ_API_KEY is missing from environment variables.")

        self.client = Groq(api_key=self.api_key)

    # Normal LLM Response
    def generate_response(self, prompt, system_prompt=None, temperature=0.3, max_tokens=1024):
        if system_prompt is None:
            system_prompt = (
                "You are TeleScope AI, an assistant specialized in "
                "analyzing Egyptian telecom customer feedback. "
                "Answer clearly and accurately."
            )

        response = self.client.chat.completions.create(model=self.model, messages=[{"role": "system",
                                                                                    "content": system_prompt},
                                                                                    {"role": "user",
                                                                                     "content": prompt}],
                                                                                     temperature=temperature,
                                                                                     max_tokens=max_tokens)

        return response.choices[0].message.content

    # LLM with Tool Calling
    def generate_with_tools(self, prompt, tools, system_prompt=None, temperature=0.3, max_tokens=1024, tool_choice="auto"):
        if system_prompt is None:
            system_prompt = (
                "You are TeleScope AI, an intelligent assistant "
                "specialized in Egyptian telecom services, offers, "
                "and customer feedback. "
                "Use available tools when necessary to answer "
                "the user's question accurately."
            )

        response = self.client.chat.completions.create(model=self.model, messages=[{"role": "system", 
                                                                                    "content": system_prompt},
                                                                                    {"role": "user",
                                                                                     "content": prompt}],
                                                                                     tools=tools,
                                                                                     tool_choice=tool_choice,
                                                                                     temperature=temperature,
                                                                                     max_tokens=max_tokens)

        message = response.choices[0].message

        # Extract Tool Calls
        tool_calls = []
        if message.tool_calls:
            for tool_call in message.tool_calls:
                arguments = tool_call.function.arguments

                try:
                    arguments = json.loads(arguments)

                except json.JSONDecodeError:
                    arguments = {"raw_arguments": arguments}

                tool_calls.append({"id": tool_call.id, "name": tool_call.function.name, "arguments": arguments})

    
        # Return Structured Response
        return {"content": message.content, "tool_calls": tool_calls, "finish_reason": response.choices[0].finish_reason}