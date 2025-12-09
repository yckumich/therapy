# Counselor Platform – Local Setup Notes

This project uses environment variables for LLM-related configuration.  
The `.env` file is currently missing the following keys:

- `OPENAI_API_KEY`
- `LANGSMITH_API_KEY`

To run the project with LLM features enabled:

1. Obtain your own API keys from:
   - OpenAI: https://platform.openai.com/
   - LangSmith: https://smith.langchain.com/

2. Add them to your local `.env` file in the project root:

   ```bash
   OPENAI_API_KEY=your_openai_key_here
   LANGSMITH_API_KEY=your_langsmith_key_here