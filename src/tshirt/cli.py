from __future__ import annotations

import sys

import click


@click.group(invoke_without_command=True)
@click.option("--dry-run", is_flag=True, help="Render image and create product, but skip placing the order.")
@click.option("--subscript", default=None, help="Smaller attribution text rendered below the main text.")
@click.pass_context
def main(ctx: click.Context, dry_run: bool, subscript: str | None) -> None:
    """Order a custom t-shirt from stdin text via Printify.

    Pipe text to place an order:

        echo "Hello, World!" | tshirt

    Or configure first:

        tshirt setup
    """
    if ctx.invoked_subcommand is not None:
        return

    # Read from stdin
    if sys.stdin.isatty():
        click.echo(ctx.get_help())
        return

    text = sys.stdin.read().strip()
    if not text:
        raise click.ClickException("No text provided on stdin.")

    # Lazy import to keep startup fast
    from tshirt.order import place_order

    try:
        place_order(text, dry_run=dry_run, subscript=subscript)
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc))
    except RuntimeError as exc:
        raise click.ClickException(str(exc))


@main.command()
def setup() -> None:
    """Interactive wizard to configure API credentials and shipping address."""
    from tshirt.setup_wizard import run

    try:
        run()
    except RuntimeError as exc:
        raise click.ClickException(str(exc))
