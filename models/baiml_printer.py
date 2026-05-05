import logging

import requests

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class BaimlPrinter(models.Model):
    _name = "baiml.printer"
    _description = "Impresora Zebra registrada en el agente HTTP"
    _order = "modelo, name"

    name = fields.Char(required=True, string="Nombre")
    agente_url = fields.Char(
        required=True,
        string="URL del agente",
        help="Base URL del agente HTTP en la planta. "
             "Ej: http://192.168.195.164:8088",
    )
    printer_id_agente = fields.Char(
        required=True,
        string="ID en el agente",
        help="Identificador de la impresora dentro del agente "
             "(ej: zd220-pedidos, zd420-produccion).",
    )
    modelo = fields.Selection(
        [("ZD220", "Zebra ZD220"), ("ZD420", "Zebra ZD420"), ("otro", "Otro")],
        default="ZD220",
        required=True,
    )
    ubicacion = fields.Char()
    tipos_soportados = fields.Char(
        help="Lista separada por comas de tipos de etiqueta que esta impresora "
             "acepta (ej: 'producto-barcode,produccion'). Se usa para sugerir "
             "automaticamente la impresora segun el tipo elegido en el wizard.",
    )
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        default=lambda self: self.env.company,
        required=True,
    )

    def _url(self, path):
        base = (self.agente_url or "").rstrip("/")
        if not base:
            raise UserError(_("La impresora %s no tiene URL del agente.") % self.name)
        return f"{base}{path}"

    def imprimir(self, tipo, data, cantidad=1):
        """POST /imprimir/{printer_id_agente} al agente HTTP. Devuelve la
        lista de job_ids generados (uno por copia)."""
        self.ensure_one()
        if cantidad < 1:
            raise UserError(_("La cantidad debe ser >= 1."))
        url = self._url(f"/imprimir/{self.printer_id_agente}")
        payload = {"tipo": tipo, "data": data}
        job_ids = []
        for _i in range(cantidad):
            try:
                r = requests.post(url, json=payload, timeout=30)
            except requests.RequestException as e:
                raise UserError(
                    _("No se pudo conectar al agente %s: %s") % (self.agente_url, e)
                )
            if r.status_code != 200:
                raise UserError(
                    _("Agente respondio %s: %s") % (r.status_code, r.text[:300])
                )
            job = r.json()
            job_id = job.get("id") or ""
            job_ids.append(job_id)
            if job.get("estado") == "failed":
                raise UserError(
                    _("Job %s fallo en el agente: %s") % (job_id, job.get("error"))
                )
        return job_ids
