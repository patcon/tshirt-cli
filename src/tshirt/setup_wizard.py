from __future__ import annotations

import click

from tshirt import config
from tshirt.printify import PrintifyClient


def _pick(prompt: str, items: list[dict], label_fn) -> dict:
    """Display a numbered list and return the chosen item."""
    for i, item in enumerate(items, 1):
        click.echo(f"  {i}. {label_fn(item)}")
    while True:
        choice = click.prompt(prompt, type=int)
        if 1 <= choice <= len(items):
            return items[choice - 1]
        click.echo(f"Please enter a number between 1 and {len(items)}.")


def run() -> None:
    click.echo("=== tshirt setup ===\n")

    api_key = click.prompt("Printify API key", hide_input=True)

    with PrintifyClient(api_key) as client:
        # --- Shop ---
        click.echo("\nFetching your shops...")
        shops = client.get_shops()
        if not shops:
            raise click.ClickException("No shops found in your Printify account.")
        shop = _pick("Select shop", shops, lambda s: f"{s['title']} (id={s['id']})")
        shop_id = str(shop["id"])

        # --- Blueprint ---
        click.echo("\nFetching catalog blueprints (t-shirts)...")
        all_blueprints = client.get_blueprints()
        tshirts = [
            b for b in all_blueprints
            if "shirt" in b.get("title", "").lower() or "tee" in b.get("title", "").lower()
        ]
        if not tshirts:
            tshirts = all_blueprints  # fallback: show all
        blueprint = _pick(
            "Select blueprint",
            tshirts,
            lambda b: f"{b['title']} (id={b['id']})",
        )
        blueprint_id = blueprint["id"]

        # --- Print provider ---
        click.echo("\nFetching print providers...")
        providers = client.get_print_providers(blueprint_id)
        provider = _pick(
            "Select print provider",
            providers,
            lambda p: f"{p['title']} (id={p['id']})",
        )
        print_provider_id = provider["id"]

        # --- Variant ---
        click.echo("\nFetching variants...")
        variants = client.get_variants(blueprint_id, print_provider_id)
        if not variants:
            raise click.ClickException("No variants returned for this provider.")
        variant = _pick(
            "Select variant",
            variants,
            lambda v: (
                f"{v.get('title', v.get('id'))} — "
                f"${v.get('cost', 0)/100:.2f} cost"
                if v.get('cost') else str(v.get('title', v.get('id')))
            ),
        )
        variant_id = variant["id"]
        # Use cost + 100% markup as listing price, or default 2000
        cost = variant.get("cost", 0)
        price_cents = cost * 2 if cost else 2000

    # --- Shipping address ---
    click.echo("\n--- Shipping address ---")
    shipping = {
        "name": click.prompt("Full name"),
        "address1": click.prompt("Address line 1"),
        "address2": click.prompt("Address line 2 (optional)", default=""),
        "city": click.prompt("City"),
        "region": click.prompt("State/Province code (e.g. ON, CA)"),
        "zip": click.prompt("Postal/ZIP code"),
        "country": click.prompt("Country code (e.g. CA, US)"),
        "email": click.prompt("Email"),
        "phone": click.prompt("Phone (optional)", default=""),
    }
    # Remove empty optional fields
    shipping = {k: v for k, v in shipping.items() if v}

    cfg = {
        "api_key": api_key,
        "shop_id": shop_id,
        "blueprint_id": blueprint_id,
        "print_provider_id": print_provider_id,
        "variant_id": variant_id,
        "price_cents": price_cents,
        "shipping": shipping,
    }
    config.save(cfg)
    click.echo(f"\nConfig saved to {config.CONFIG_PATH}")
    click.echo("Run `echo 'Hello!' | tshirt` to place your first order.")
