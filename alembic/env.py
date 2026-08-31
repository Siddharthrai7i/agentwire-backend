import os
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool

from alembic import context

# Ensure backend root is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Load .env variables
try:
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=ROOT_DIR / ".env")
except ImportError:
    pass

# Import SQLAlchemy Base and models for Alembic autogenerate
from models import Article, Base, User
from services.database import DATABASE_URL

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name:
    fileConfig(config.config_file_name)

# Set target metadata for autogenerate support
target_metadata = Base.metadata

# Set SQLAlchemy URL dynamically from environment
config.set_main_option("sqlalchemy.url", DATABASE_URL)


def process_revision_directives(context, revision, directives):
    """
    Automatically assigns sequential revision IDs (0001, 0002, 0003...)
    and auto-detects DB changes (CreateTable, AddColumn, DropTable) to auto-generate exact file names!
    """
    script = context.script
    rev_numbers = []
    for rev in script.walk_revisions():
        if rev.revision and rev.revision.isdigit():
            rev_numbers.append(int(rev.revision))
    next_num = max(rev_numbers) + 1 if rev_numbers else 1

    for directive in directives:
        directive.rev_id = f"{next_num:04d}"

        # If user didn't pass a custom message (-m), auto-generate description from DB schema changes!
        if not directive.message or directive.message.strip() in ["", "auto_migration"]:
            detected_names = []
            if hasattr(directive, "upgrade_ops") and directive.upgrade_ops:
                for op in directive.upgrade_ops.ops:
                    op_type = type(op).__name__
                    if op_type == "CreateTableOp":
                        detected_names.append(f"create_{op.table_name}_table")
                    elif op_type == "DropTableOp":
                        detected_names.append(f"drop_{op.table_name}_table")
                    elif op_type == "AddColumnOp":
                        detected_names.append(
                            f"add_{op.column_name}_to_{op.table_name}"
                        )
                    elif op_type == "DropColumnOp":
                        detected_names.append(
                            f"drop_{op.column_name}_from_{op.table_name}"
                        )
                    elif op_type == "ModifyTableOps":
                        for sub_op in op.ops:
                            sub_type = type(sub_op).__name__
                            if sub_type == "AddColumnOp":
                                col_name = getattr(sub_op.column, "name", "column")
                                detected_names.append(
                                    f"add_{col_name}_to_{op.table_name}"
                                )

            if detected_names:
                directive.message = "_and_".join(detected_names[:3])
            else:
                directive.message = "auto_schema_update"


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            process_revision_directives=process_revision_directives,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
