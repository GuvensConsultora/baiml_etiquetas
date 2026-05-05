from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import html_escape


class ImprimirEtiquetaWizard(models.TransientModel):
    _name = "baiml.imprimir.etiqueta.wizard"
    _description = "Wizard para imprimir etiqueta de producto (barcode o mini)"

    product_tmpl_ids = fields.Many2many(
        "product.template",
        string="Productos",
    )
    tipo = fields.Selection(
        [
            ("producto-barcode", "Barcode 100x35 (ZD420 produccion)"),
            ("producto-mini", "Mini 93x10 (ZD220 despacho)"),
        ],
        default="producto-barcode",
        required=True,
    )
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
            res["product_tmpl_ids"] = [(6, 0, active_ids)]
        # Sugerir impresora default para el tipo "producto-barcode"
        printer = self.env["baiml.printer"].search([
            ("active", "=", True),
            ("tipos_soportados", "ilike", "producto-barcode"),
        ], limit=1)
        if printer:
            res["printer_id"] = printer.id
        return res

    @api.onchange("tipo")
    def _onchange_tipo(self):
        for w in self:
            if not w.tipo:
                continue
            printer = self.env["baiml.printer"].search([
                ("active", "=", True),
                ("tipos_soportados", "ilike", w.tipo),
            ], limit=1)
            if printer:
                w.printer_id = printer

    def action_imprimir(self):
        self.ensure_one()
        if not self.product_tmpl_ids:
            raise UserError(_("Seleccione al menos un producto."))
        if self.cantidad < 1:
            raise UserError(_("Cantidad debe ser >= 1."))
        for product in self.product_tmpl_ids:
            data = self._build_data(product)
            jobs = self.printer_id.imprimir(self.tipo, data, cantidad=self.cantidad)
            self._post_chatter(product, jobs)
        return {"type": "ir.actions.act_window_close"}

    def _build_data(self, product):
        codigo = product.default_code or product.barcode or str(product.id)
        descripcion = product.name or ""
        if self.tipo == "producto-barcode":
            return {
                "codigo": codigo,
                "contiene": 1,
                "descripcion": descripcion,
                "fecha": fields.Date.context_today(self).isoformat(),
            }
        if self.tipo == "producto-mini":
            return {
                "codigo": codigo,
                "descripcion": descripcion[:30],
            }
        raise UserError(_("Tipo no soportado: %s") % self.tipo)

    def _post_chatter(self, product, job_ids):
        body = (
            f"<p><strong>Etiqueta {html_escape(self.tipo)}</strong> "
            f"enviada a {html_escape(self.printer_id.name)} "
            f"({html_escape(self.printer_id.modelo)}).</p>"
            f"<p>Cantidad: {html_escape(str(self.cantidad))} | "
            f"job_ids: {html_escape(', '.join(job_ids) or '-')}</p>"
        )
        product.message_post(
            body=Markup(body),
            subject=_("Etiqueta enviada"),
            message_type="comment",
            subtype_xmlid="mail.mt_note",
        )
