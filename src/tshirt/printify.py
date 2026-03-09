import base64
import httpx

BASE_URL = "https://api.printify.com/v1"


class PrintifyClient:
    def __init__(self, api_key: str):
        self._client = httpx.Client(
            base_url=BASE_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=60.0,
        )

    def _raise(self, resp: httpx.Response) -> None:
        if resp.is_error:
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            raise RuntimeError(
                f"Printify API error {resp.status_code}: {detail}"
            )

    # --- Shops ---

    def get_shops(self) -> list[dict]:
        resp = self._client.get("/shops.json")
        self._raise(resp)
        return resp.json()

    # --- Catalog ---

    def get_blueprints(self) -> list[dict]:
        resp = self._client.get("/catalog/blueprints.json")
        self._raise(resp)
        return resp.json()

    def get_print_providers(self, blueprint_id: int) -> list[dict]:
        resp = self._client.get(
            f"/catalog/blueprints/{blueprint_id}/print_providers.json"
        )
        self._raise(resp)
        return resp.json()

    def get_variants(self, blueprint_id: int, print_provider_id: int) -> list[dict]:
        resp = self._client.get(
            f"/catalog/blueprints/{blueprint_id}/print_providers/{print_provider_id}/variants.json"
        )
        self._raise(resp)
        data = resp.json()
        # API returns {"variants": [...]} or just a list
        if isinstance(data, dict):
            return data.get("variants", [])
        return data

    # --- Image upload ---

    def upload_image(self, filename: str, png_bytes: bytes) -> str:
        """Upload PNG bytes, return image ID."""
        encoded = base64.b64encode(png_bytes).decode()
        resp = self._client.post(
            "/uploads/images.json",
            json={"file_name": filename, "contents": encoded},
        )
        self._raise(resp)
        return resp.json()["id"]

    # --- Products ---

    def create_product(
        self,
        shop_id: str,
        title: str,
        blueprint_id: int,
        print_provider_id: int,
        variant_id: int,
        price_cents: int,
        image_id: str,
    ) -> str:
        """Create a product, return product ID."""
        payload = {
            "title": title,
            "blueprint_id": blueprint_id,
            "print_provider_id": print_provider_id,
            "variants": [
                {
                    "id": variant_id,
                    "price": price_cents,
                    "is_enabled": True,
                }
            ],
            "print_areas": [
                {
                    "variant_ids": [variant_id],
                    "placeholders": [
                        {
                            "position": "front",
                            "images": [
                                {
                                    "id": image_id,
                                    "x": 0.5,
                                    "y": 0.5,
                                    "scale": 1.0,
                                    "angle": 0,
                                }
                            ],
                        }
                    ],
                }
            ],
        }
        resp = self._client.post(
            f"/shops/{shop_id}/products.json", json=payload
        )
        self._raise(resp)
        return resp.json()["id"]

    # --- Orders ---

    def create_order(
        self,
        shop_id: str,
        product_id: str,
        variant_id: int,
        address: dict,
        external_id: str,
    ) -> dict:
        payload = {
            "external_id": external_id,
            "line_items": [
                {
                    "product_id": product_id,
                    "variant_id": variant_id,
                    "quantity": 1,
                }
            ],
            "shipping_method": 1,
            "send_shipping_notification": False,
            "address_to": address,
        }
        resp = self._client.post(
            f"/shops/{shop_id}/orders.json", json=payload
        )
        self._raise(resp)
        return resp.json()

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
