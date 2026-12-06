"""Alembic environment for lenApp models."""

from importlib import import_module

from alembic import context
from sqlalchemy import create_engine, inspect

from lenapi import Model
from lenapi.project import project_namespace, project_object_name
from lenapi.migration_render import render_migration_item

config = context.config


def include_migration_object(obj, name, type_, reflected, compare_to):
    if type_ == "table" and name == project_object_name("lenapi_background_jobs"):
        return config.attributes.get("lenapi_include_background_jobs", False)
    namespace = config.attributes.get("lenapi_project_namespace") or project_namespace()
    if type_ == "table" and namespace and not name.startswith(f"{namespace}_"):
        return False
    if type_ != "table" and namespace:
        table = getattr(obj, "table", None)
        if table is not None and not table.name.startswith(f"{namespace}_"):
            return False
    # A newer LenApi naming convention can assign a name to a unique
    # constraint that an older database already has unnamed. Treat matching
    # column sets as the same constraint instead of generating a duplicate.
    if type_ == "unique_constraint" and not reflected:
        bind = context.get_context().bind
        table = getattr(obj, "table", None)
        columns = tuple(column.name for column in getattr(obj, "columns", ()))
        if bind is not None and table is not None and columns:
            try:
                existing = inspect(bind).get_unique_constraints(table.name)
            except Exception:
                existing = ()
            if any(
                not item.get("name") and tuple(item.get("column_names") or ()) == columns
                for item in existing
            ):
                return False
    return True


def load_app():
    app_path = config.attributes.get("app_import_string", "main:app")
    module_name, _, attribute_path = app_path.partition(":")
    package_name = module_name.rpartition(".")[0]
    models_module = f"{package_name}.app.models" if package_name else "app.models"
    try:
        import_module(models_module)
    except ModuleNotFoundError as exc:
        if exc.name not in {"app", "app.models", models_module, f"{package_name}.app"}:
            raise
    app = import_module(module_name)
    for name in attribute_path.split(".") if attribute_path else []:
        app = getattr(app, name)
    return app


def run_migrations_offline():
    app = load_app()
    context.configure(
        url=app.database.engine.url.render_as_string(hide_password=False),
        target_metadata=Model.metadata,
        version_table=project_object_name("alembic_version"),
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        include_object=include_migration_object,
        render_item=render_migration_item,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    app = load_app()
    engine = app.database.engine

    def configure_and_run(connection):
        context.configure(
            connection=connection,
            target_metadata=Model.metadata,
            version_table=project_object_name("alembic_version"),
            compare_type=True,
            include_object=include_migration_object,
            render_item=render_migration_item,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()

    supplied_connection = config.attributes.get("connection")
    if supplied_connection is not None:
        configure_and_run(supplied_connection)
        return

    with engine.connect() as connection:
        existing_tables = set(inspect(connection).get_table_names()) - {project_object_name("alembic_version")}
        if connection.in_transaction():
            connection.commit()
        if (config.attributes.get("lenapi_initial_revision", False) and existing_tables
                and connection.dialect.name == "sqlite"):
            with create_engine("sqlite://").connect() as empty_connection:
                configure_and_run(empty_connection)
        else:
            configure_and_run(connection)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
