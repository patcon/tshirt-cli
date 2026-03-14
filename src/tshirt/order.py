from __future__ import annotations

import time

import click

from tshirt import config, image
from tshirt.printify import PrintifyClient


def place_order(text: str, dry_run: bool = False, subscript: str | None = None) -> None:
    cfg = config.load()

    api_key = cfg["api_key"]
    shop_id = cfg["shop_id"]
    blueprint_id = cfg["blueprint_id"]
    print_provider_id = cfg["print_provider_id"]
    variant_id = cfg["variant_id"]
    price_cents = cfg.get("price_cents", 2000)
    shipping = cfg["shipping"]

    click.echo("Rendering image...")
    png_bytes = image.render_text(text, subscript=subscript)

    if dry_run:
        preview_path = "tshirt-preview.png"
        with open(preview_path, "wb") as f:
            f.write(png_bytes)
        click.echo(f"Dry run: preview saved to {preview_path}")
        return

    with PrintifyClient(api_key) as client:
        click.echo("Uploading image to Printify...")
        image_id = client.upload_image("tshirt-text.png", png_bytes)

        click.echo("Creating product...")
        title = f"tshirt-cli: {text[:40]}"
        product_id = client.create_product(
            shop_id=shop_id,
            title=title,
            blueprint_id=blueprint_id,
            print_provider_id=print_provider_id,
            variant_id=variant_id,
            price_cents=price_cents,
            image_id=image_id,
        )

        click.echo("\n--- Order Confirmation ---")
        click.echo(f"  Text       : {text}")
        click.echo(f"  Product ID : {product_id}")
        click.echo(f"  Variant ID : {variant_id}")
        click.echo(f"  Ship to    : {shipping.get('name')}, {shipping.get('city')}, {shipping.get('country')}")
        click.echo(
            "\nNOTE: This will charge your Printify account. "
            "Confirm before proceeding."
        )

        if not click.confirm("Place order?"):
            click.echo("Order cancelled.")
            return

        external_id = f"tshirt-cli-{int(time.time())}"
        click.echo("Placing order...")
        result = client.create_order(
            shop_id=shop_id,
            product_id=product_id,
            variant_id=variant_id,
            address=shipping,
            external_id=external_id,
        )
        click.echo(f"Order placed! ID: {result.get('id', result)}")
