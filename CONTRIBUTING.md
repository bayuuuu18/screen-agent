# Contributing to Screen Agent

Thanks for your interest in contributing! 🎉

## Getting Started

1. **Fork** the repository
2. **Clone** your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/screen-agent.git
   cd screen-agent
   ```
3. **Create a branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```
4. **Set up the environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

## Development Guidelines

### Code Style
- Follow PEP 8
- Use type hints where possible
- Add docstrings to all public functions and classes
- Keep functions focused and small

### Commit Messages
Use conventional commits:
- `feat:` — New feature
- `fix:` — Bug fix
- `docs:` — Documentation changes
- `refactor:` — Code refactoring
- `test:` — Adding or updating tests
- `chore:` — Maintenance tasks

Example: `feat: add voice input support`

### Pull Requests
1. Update documentation if needed
2. Keep PRs focused — one feature/fix per PR
3. Write a clear description of what you changed and why
4. Link any related issues

## What to Work On

### Good First Issues
- 🐛 Fixing bugs
- 📝 Improving documentation
- ✨ Adding new action types (gesture support, drawing)
- 🧪 Writing tests
- 🌍 Platform-specific improvements

### Feature Ideas
- Voice input (speech-to-text)
- Screen recording for training data
- Element highlighting overlay
- Web UI dashboard
- Plugin system
- Multi-monitor support
- Undo/rollback for actions

## Reporting Bugs

Open an issue with:
- Steps to reproduce
- Expected behavior
- Actual behavior
- Screenshots if relevant
- Your OS, Python version, and provider (OpenAI/Ollama)

## Questions?

Open a discussion or issue — we're happy to help!

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
