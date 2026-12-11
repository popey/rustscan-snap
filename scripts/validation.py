"""Validation gates that remain active under Python optimization."""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def validate_metadata(installed, recipe):
    for field in ('name', 'version', 'base', 'confinement', 'grade'):
        require(field in installed and field in recipe,
                f'missing metadata field: {field}')
        require(installed[field] == recipe[field],
                f'installed {field}: {installed[field]!r}, expected {recipe[field]!r}')
