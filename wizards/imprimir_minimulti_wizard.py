from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import html_escape


class ImprimirMiniMultiWizard(models.TransientModel):
    _name = "baiml.imprimir.minimulti.wizard"
    _description = "Wizard para imprimir tira mini-multi (3 productos)"

    product_tmpl_ids = fields.Many2many(
        "product.template",
        string="Productos",
    )
    bandas = fields.Integer(default=3, readonly=True)
    cantidad = fields.Integer(default=1, required=True)
    printer_id = fields.Many2one(
        "baiml.printer",
        string="Impresora",
        required=True,
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_ids = self.env.context.get("active_ids") or []
        active_model = self.env.context.get("active_model")
        if active_model == "product.template" and active_ids:
            if len(active_ids) != 3:
                raise UserError(_(
                    "Mini-multi requiere exactamente 3 productos seleccionados. "
                    "Tenes %s seleccionados."
                ) % len(active_ids))
            res["product_tmpl_ids"] = [(6, 0, active_ids)]
        printer = self.env["baiml.printer"].search([
            ("active", "=", True),
            ("tipos_soportados", "ilike", "mini-multi"),
        ], limit=1)
        if printer:
            res["printer_id"] = printer.id
        return res

    def action_imprimir(self):
        self.ensure_one()
        if len(self.product_tmpl_ids) != 3:
            raise UserError(_("Seleccione exactamente 3 productos."))
        if self.cantidad < 1:
            raise UserError(_("Cantidad debe ser >= 1."))
        codigos = [
            p.default_code or p.barcode or str(p.id)
            for p in self.product_tmpl_ids
        ]
        data = {"codigos": codigos, "bandas": 3}
        jobs = self.printer_id.imprimir("mini-multi", data, cantidad=self.cantidad)
        body = (
            f"<p><strong>Mini-multi</strong> enviada a "
            f"{html_escape(self.printer_id.name)}.</p>"
            f"<p>Codigos: {html_escape(', '.join(codigos))} | "
            f"Cantidad: {html_escape(str(self.cantidad))} | "
            f"job_ids: {html_escape(', '.join(jobs) or '-')}</p>"
        )
        for product in self.product_tmpl_ids:
            product.message_post(
                body=Markup(body),
                subject=_("Etiqueta mini-multi enviada"),
                message_type="comment",
                subtype_xmlid="mail.mt_note",
            )
        return {"type": "ir.actions.act_window_close"}
