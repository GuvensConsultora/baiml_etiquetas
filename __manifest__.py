{
    "name": "BAIML — Etiquetas Zebra (agente HTTP)",
    "version": "19.0.1.0.0",
    "author": "Yagüven C.G.",
    "website": "https://yaguven.com",
    "category": "Inventory",
    "summary": (
        "Acciones desde la lista de productos para imprimir etiquetas Zebra "
        "(Code 128) via agente HTTP en la planta. Soporta producto-barcode, "
        "producto-mini y mini-multi (tira de 3)."
    ),
    "depends": [
        "base",
        "mail",
        "product",
        "stock",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/baiml_printer_views.xml",
        "views/imprimir_etiqueta_wizard_views.xml",
        "views/imprimir_minimulti_wizard_views.xml",
        "views/menu_views.xml",
        "data/baiml_printer_data.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
