# Copyright 2026 Ledo Enterprises
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from datetime import date

from odoo import Command
from odoo.tests.common import TransactionCase

from ..models.accounting_none import AccountingNone


class TestQuery(TransactionCase):
    """A query summing stored fields, the path that runs in SQL."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.currency = cls.env["res.currency"].create({"name": "MQX", "symbol": "q"})
        for day, rate in ((date(2031, 1, 5), 2.0), (date(2031, 1, 20), 3.0)):
            cls.env["res.currency.rate"].create(
                {"currency_id": cls.currency.id, "name": day, "rate": rate}
            )
        cls.report = cls.env["mis.report"].create(
            {
                "name": "query test report",
                "query_ids": [
                    Command.create(
                        {
                            "name": "rates",
                            "model_id": cls.env["ir.model"]._get_id(
                                "res.currency.rate"
                            ),
                            "field_ids": [
                                Command.set(
                                    [
                                        cls.env.ref(
                                            "base.field_res_currency_rate__rate"
                                        ).id,
                                        cls.env.ref(
                                            "base.field_res_currency_rate__currency_id"
                                        ).id,
                                    ]
                                )
                            ],
                            "date_field": cls.env.ref(
                                "base.field_res_currency_rate__name"
                            ).id,
                            "domain": f"[('currency_id', '=', {cls.currency.id})]",
                            "aggregate": "sum",
                        }
                    )
                ],
                "kpi_ids": [
                    Command.create(
                        {
                            "name": "total",
                            "description": "total",
                            "expression": "rates.rate",
                        }
                    ),
                    Command.create(
                        {"name": "n", "description": "n", "expression": "rates.count"}
                    ),
                ],
            }
        )

    def evaluate(self, date_from, date_to):
        aep = self.report._prepare_aep(self.env.company)
        return self.report.evaluate(aep, date_from, date_to)

    def test_sum_of_stored_fields(self):
        result = self.evaluate(date(2031, 1, 1), date(2031, 1, 31))
        self.assertEqual((result["total"], result["n"]), (5.0, 2))

    def test_sum_over_no_records(self):
        result = self.evaluate(date(2031, 2, 1), date(2031, 2, 28))
        self.assertEqual((result["total"], result["n"]), (AccountingNone, 0))

    def test_a_field_that_cannot_be_summed_is_logged(self):
        with self.assertLogs("odoo.addons.mis_builder.models.mis_report", "ERROR"):
            data = self.report._fetch_queries(date(2031, 1, 1), date(2031, 1, 31))
        self.assertIs(data["rates"].currency_id, AccountingNone)
        self.assertEqual(data["rates"].rate, 5.0)
