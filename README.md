# PERSEUS core

PERSEUS is a compute project management software for scientific HPC centers. It allows you to
* professionalize your workflows
* deploy center-wide automation
* fully customize workflow items (states), (micro)services and reports

To learn more about PERSEUS, please visit the following:
* [PERSEUS main repository](https://github.com/pc2-perseus/perseus)
* [Documentation](https://perseus-project.pc2.uni-paderborn.de/docs/)
* [Live demo](https://perseus-project.pc2.uni-paderborn.de/preview/)

## Development

This project uses [uv](https://docs.astral.sh/uv/) for dependency management.

Install the locked dependencies:

```sh
uv sync
```

Add a runtime dependency:

```sh
uv add <package>
```

Add a development dependency:

```sh
uv add --dev <package>
```

## License

This project is licensed under the terms of the **MIT License**.
See the [LICENSE](./LICENSE) file for details.
