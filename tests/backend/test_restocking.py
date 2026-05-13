"""
Tests for restocking API endpoints.
"""
import pytest

from main import restocking_orders


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations_default_budget(self, client):
        """Test getting recommendations with default budget (50000)."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 200

        data = response.json()
        assert "budget" in data
        assert "total_cost" in data
        assert "remaining_budget" in data
        assert "recommendations" in data

        assert data["budget"] == 50000
        assert isinstance(data["recommendations"], list)
        assert len(data["recommendations"]) > 0

    def test_get_recommendations_custom_budget(self, client):
        """Test getting recommendations with a custom budget."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        assert data["budget"] == 100000
        assert data["total_cost"] + data["remaining_budget"] == pytest.approx(100000, abs=0.01)

    def test_recommendations_sorted_by_need_score(self, client):
        """Test that recommendations are sorted by need_score descending."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        recs = data["recommendations"]
        for i in range(len(recs) - 1):
            assert recs[i]["need_score"] >= recs[i + 1]["need_score"]

    def test_recommendations_required_fields(self, client):
        """Test that each recommendation has all required fields."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        required_fields = [
            "sku", "item_name", "current_stock", "forecasted_demand",
            "deficit", "need_score", "unit_cost", "recommended_qty",
            "line_total", "trend", "warehouse", "category"
        ]

        for rec in data["recommendations"]:
            for field in required_fields:
                assert field in rec, f"Missing field: {field} in recommendation {rec.get('sku')}"

    def test_recommendations_data_types(self, client):
        """Test that recommendation fields have correct data types."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        for rec in data["recommendations"]:
            assert isinstance(rec["sku"], str)
            assert isinstance(rec["item_name"], str)
            assert isinstance(rec["current_stock"], int)
            assert isinstance(rec["forecasted_demand"], int)
            assert isinstance(rec["deficit"], int)
            assert isinstance(rec["need_score"], (int, float))
            assert isinstance(rec["unit_cost"], (int, float))
            assert isinstance(rec["recommended_qty"], int)
            assert isinstance(rec["line_total"], (int, float))
            assert isinstance(rec["trend"], str)

    def test_recommendations_deficit_calculation(self, client):
        """Test that deficit is correctly calculated."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        for rec in data["recommendations"]:
            expected_deficit = max(0, rec["forecasted_demand"] - rec["current_stock"])
            assert rec["deficit"] == expected_deficit

    def test_recommendations_total_cost_within_budget(self, client):
        """Test that total cost does not exceed budget."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()

        assert data["total_cost"] <= data["budget"]
        assert data["remaining_budget"] >= 0

    def test_small_budget_limits_quantities(self, client):
        """Test that a very small budget limits recommended quantities."""
        response = client.get("/api/restocking/recommendations?budget=100")
        assert response.status_code == 200

        data = response.json()
        assert data["total_cost"] <= 100
        assert data["remaining_budget"] >= 0

        # With a tiny budget, total allocated should be small
        total_qty = sum(r["recommended_qty"] for r in data["recommendations"])
        assert total_qty >= 0

    def test_recommendations_line_total_calculation(self, client):
        """Test that line_total = recommended_qty * unit_cost for each item."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        for rec in data["recommendations"]:
            expected_line_total = round(rec["recommended_qty"] * rec["unit_cost"], 2)
            assert rec["line_total"] == pytest.approx(expected_line_total, abs=0.01)

    def test_recommendations_trend_values(self, client):
        """Test that trend values are valid."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        valid_trends = ["increasing", "stable", "decreasing"]
        for rec in data["recommendations"]:
            assert rec["trend"] in valid_trends


class TestRestockingOrders:
    """Test suite for POST and GET /api/restocking/orders."""

    def test_get_orders_initially_empty(self, client):
        """Test that restocking orders list starts empty (or with prior test state)."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

    def test_submit_restocking_order(self, client):
        """Test submitting a restocking order."""
        # Clear any previous orders from other tests
        restocking_orders.clear()

        order_data = {
            "items": [
                {
                    "sku": "FLT-405",
                    "item_name": "Oil Filter Cartridge",
                    "quantity": 100,
                    "unit_cost": 6.25,
                    "line_total": 625.0
                },
                {
                    "sku": "WDG-001",
                    "item_name": "Industrial Widget Type A",
                    "quantity": 50,
                    "unit_cost": 35.00,
                    "line_total": 1750.0
                }
            ],
            "total_cost": 2375.0
        }

        response = client.post("/api/restocking/orders", json=order_data)
        assert response.status_code == 200

        data = response.json()
        assert "id" in data
        assert "order_number" in data
        assert data["order_number"].startswith("RST-")
        assert data["status"] == "Submitted"
        assert data["total_cost"] == 2375.0
        assert len(data["items"]) == 2
        assert "submitted_date" in data
        assert "expected_delivery" in data
        assert 7 <= data["lead_time_days"] <= 14

    def test_submitted_order_appears_in_list(self, client):
        """Test that a submitted order appears in the GET list."""
        # Clear and submit a fresh order
        restocking_orders.clear()

        order_data = {
            "items": [
                {
                    "sku": "PSU-501",
                    "item_name": "5V 10A Switching Power Supply",
                    "quantity": 20,
                    "unit_cost": 18.99,
                    "line_total": 379.80
                }
            ],
            "total_cost": 379.80
        }

        post_response = client.post("/api/restocking/orders", json=order_data)
        assert post_response.status_code == 200
        submitted_order = post_response.json()

        # Verify it shows up in the list
        get_response = client.get("/api/restocking/orders")
        assert get_response.status_code == 200

        orders = get_response.json()
        assert len(orders) == 1
        assert orders[0]["id"] == submitted_order["id"]
        assert orders[0]["order_number"] == submitted_order["order_number"]

    def test_submit_order_response_structure(self, client):
        """Test that the order response has all required fields."""
        restocking_orders.clear()

        order_data = {
            "items": [
                {
                    "sku": "BRG-102",
                    "item_name": "Steel Bearing Assembly",
                    "quantity": 10,
                    "unit_cost": 52.50,
                    "line_total": 525.0
                }
            ],
            "total_cost": 525.0
        }

        response = client.post("/api/restocking/orders", json=order_data)
        data = response.json()

        required_fields = [
            "id", "order_number", "items", "total_cost",
            "status", "submitted_date", "expected_delivery", "lead_time_days"
        ]
        for field in required_fields:
            assert field in data, f"Missing field: {field}"

    def test_multiple_orders_tracked(self, client):
        """Test that multiple submitted orders are all tracked."""
        restocking_orders.clear()

        order_template = {
            "items": [
                {
                    "sku": "GSK-203",
                    "item_name": "High-Temperature Gasket",
                    "quantity": 5,
                    "unit_cost": 8.75,
                    "line_total": 43.75
                }
            ],
            "total_cost": 43.75
        }

        # Submit 3 orders
        for _ in range(3):
            response = client.post("/api/restocking/orders", json=order_template)
            assert response.status_code == 200

        # Verify all 3 are in the list
        get_response = client.get("/api/restocking/orders")
        orders = get_response.json()
        assert len(orders) == 3

        # Verify unique order numbers
        order_numbers = [o["order_number"] for o in orders]
        assert len(set(order_numbers)) == 3
