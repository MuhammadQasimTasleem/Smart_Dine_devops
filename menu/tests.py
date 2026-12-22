from decimal import Decimal
from django.test import TestCase
from admin_panel.models import Category, MenuItem


class MenuApiTests(TestCase):
    def setUp(self):
        self.pizza = Category.objects.create(name="Pizza", slug="pizza", is_active=True)
        self.drinks = Category.objects.create(name="Drinks", slug="drinks", is_active=True)
        self.hidden = Category.objects.create(name="Hidden", slug="hidden", is_active=False)

        self.margherita = MenuItem.objects.create(
            name="Margherita Pizza",
            description="Classic mozzarella and tomato",
            price=Decimal("299.00"),
            category=self.pizza,
            is_veg=True,
            is_available=True,
            is_featured=True,
            rating=Decimal("4.5"),
        )
        self.bbq = MenuItem.objects.create(
            name="BBQ Chicken Pizza",
            description="Smoky chicken pizza",
            price=Decimal("499.00"),
            category=self.pizza,
            is_veg=False,
            is_available=True,
            is_featured=False,
            rating=Decimal("4.8"),
        )
        self.cola = MenuItem.objects.create(
            name="Fresh Lime Soda",
            description="Chilled lime beverage",
            price=Decimal("99.00"),
            category=self.drinks,
            is_veg=True,
            is_available=True,
            is_featured=True,
            rating=Decimal("4.2"),
        )
        self.unavailable = MenuItem.objects.create(
            name="Seasonal Soup",
            description="Sold out item",
            price=Decimal("150.00"),
            category=self.drinks,
            is_veg=True,
            is_available=False,
            is_featured=True,
            rating=Decimal("4.0"),
        )

    def test_menu_list_returns_only_available_items(self):
        res = self.client.get("/api/menu/")
        self.assertEqual(res.status_code, 200)
        names = [item["name"] for item in res.json()]
        self.assertEqual(len(names), 3)
        self.assertNotIn("Seasonal Soup", names)

    def test_menu_search_and_category_filter(self):
        res = self.client.get("/api/menu/?search=bbq")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([i["name"] for i in res.json()], ["BBQ Chicken Pizza"])

        res_cat = self.client.get("/api/menu/?category=drinks")
        self.assertEqual(res_cat.status_code, 200)
        self.assertEqual([i["name"] for i in res_cat.json()], ["Fresh Lime Soda"])

    def test_menu_sort_by_price(self):
        asc = self.client.get("/api/menu/?sort=price").json()
        desc = self.client.get("/api/menu/?sort=price_desc").json()
        self.assertEqual([i["price"] for i in asc], [99.0, 299.0, 499.0])
        self.assertEqual([i["price"] for i in desc], [499.0, 299.0, 99.0])

    def test_menu_detail_and_404(self):
        res = self.client.get(f"/api/menu/{self.bbq.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], "BBQ Chicken Pizza")
        self.assertEqual(res.json()["category"], "pizza")

        missing = self.client.get("/api/menu/999999/")
        self.assertEqual(missing.status_code, 404)

    def test_categories_and_featured_endpoints(self):
        cats = self.client.get("/api/menu/categories/").json()
        self.assertEqual([c["slug"] for c in cats], ["drinks", "pizza"])

        featured = self.client.get("/api/menu/featured/").json()
        names = {item["name"] for item in featured}
        self.assertEqual(names, {"Margherita Pizza", "Fresh Lime Soda"})
