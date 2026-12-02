# Contributing to dns-intel

Thank you for considering contributing to dns-intel! This is a DNS reconnaissance and asset discovery platform.

## Development

1. Fork the repository
2. Clone your fork
3. Install dependencies: `pip install -r requirements.txt`
4. Run the CLI: `python cli.py --help`
5. Add or improve modules in `core/`
6. Test your changes
7. Submit a Pull Request

## Adding Modules

New modules should:
- Inherit from `BaseModule`
- Implement `applies()` and `run()` methods
- Follow the existing patterns in `core/`
- Include proper docstrings and type hints
- Add tests in the `tests/` directory if applicable

## Reporting Issues

- Use the [Issues](https://github.com/A-z-exe/dns-intel/issues) page
- Include domain examples and expected vs actual behavior
- Label issues appropriately
