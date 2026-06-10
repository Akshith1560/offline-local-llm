# Contributing to Offline Local LLM

Thank you for your interest in contributing! This document provides guidelines and instructions.

## Code of Conduct

Be respectful, inclusive, and constructive in all interactions.

## Getting Started

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/offline-local-llm.git
cd offline-local-llm

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
cd backend
pip install -r requirements.txt

# Setup pre-commit hooks
pre-commit install
```

## Coding Standards

- **Python**: Follow PEP 8
  - Use `black` for formatting
  - Use `flake8` for linting
  - Use `mypy` for type checking

- **JavaScript/React**: Follow Airbnb style guide
  - Use `eslint` for linting
  - Use `prettier` for formatting

- **Git**: Commit messages should be clear and descriptive
  - Use present tense ("Add feature" not "Added feature")
  - Reference issues when relevant (#123)

## Testing

All contributions must include tests:

```bash
# Run tests
pytest backend/tests/

# With coverage
pytest --cov=backend backend/tests/

# Frontend tests
npm test
```

## Pull Request Process

1. Update README.md if needed
2. Add tests for new functionality
3. Ensure all tests pass
4. Request review from maintainers
5. Address review comments
6. Squash commits if requested

## Reporting Issues

Use the issue template and include:
- Clear description
- Steps to reproduce
- Expected vs actual behavior
- Environment details
- Logs or error messages

## Feature Requests

Create an issue with:
- Clear use case
- Expected behavior
- Potential implementation approach
- Any relevant references

## Questions?

Open a discussion or contact the maintainers.

Thank you for contributing! 🚀
