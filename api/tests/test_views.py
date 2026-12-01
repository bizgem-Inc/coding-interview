from rest_framework.test import APITestCase

from api.models.category import Category
from api.models.company import Company

class CategoryViewTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name="企業A")
        self.other_company = Company.objects.create(name="企業B")
        self.parent = Category.objects.create(company=self.company, name="食品")
        self.child = Category.objects.create(company=self.company, name="飲料", parent_category=self.parent)
        self.url = "/api/categories/"
        self.parent_url = f"{self.url}{self.parent.id}/"
        self.child_url = f"{self.url}{self.child.id}/"

    def test_list(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([c["name"] for c in response.data], ["食品", "飲料"])

    def test_retrieve(self):
        response = self.client.get(self.child_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "飲料")
        self.assertEqual(response.data["parent_category"], self.parent.id)

    def test_create(self):
        data = {"company": self.company.id, "name": "雑貨", "parent_category": self.parent.id}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, 201)
        category = Category.objects.get(id=response.data["id"])
        self.assertEqual(category.name, "雑貨")
        self.assertEqual(category.parent_category, self.parent)

    def test_create_invalid(self):
        other = Category.objects.create(company=self.other_company, name="衣類")
        cases = [
            {"name": "雑貨"},  # 企業がない
            {"company": self.company.id},  # 名前がない
            {"company": self.company.id, "name": ""},
            {"company": self.company.id, "name": "a" * 256},
            {"company": self.company.id, "name": "食品"},  # 同じ企業で重複
            {"company": self.company.id, "name": "雑貨", "parent_category": other.id},  # 他企業の親
        ]
        for data in cases:
            with self.subTest(data=data):
                response = self.client.post(self.url, data, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(Category.objects.count(), 3)

    def test_create_same_name_in_other_company(self):
        data = {"company": self.other_company.id, "name": "食品"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, 201)

    def test_update(self):
        data = {"company": self.company.id, "name": "ドリンク", "parent_category": None}
        response = self.client.put(self.child_url, data, format="json")
        self.assertEqual(response.status_code, 200)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "ドリンク")
        self.assertIsNone(self.child.parent_category)

    def test_partial_update(self):
        response = self.client.patch(self.child_url, {"name": "ドリンク"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "ドリンク")
        self.assertEqual(self.child.parent_category, self.parent)

    def test_update_invalid(self):
        cases = [
            (self.child_url, {"name": "食品"}),  # 重複
            (self.child_url, {"company": self.other_company.id}),  # 親と企業が食い違う
            (self.parent_url, {"parent_category": self.parent.id}),  # 自分自身
            (self.parent_url, {"parent_category": self.child.id}),  # 子孫
        ]
        for url, data in cases:
            with self.subTest(data=data):
                response = self.client.patch(url, data, format="json")
                self.assertEqual(response.status_code, 400)

    def test_destroy(self):
        response = self.client.delete(self.parent_url)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Category.objects.filter(id=self.parent.id).exists())
        self.child.refresh_from_db()
        self.assertIsNone(self.child.parent_category)  # 子は親なしで残る

    def test_not_found(self):
        url = f"{self.url}{self.company.id}/"  # カテゴリのIDではない
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
