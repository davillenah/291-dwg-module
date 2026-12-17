"""Tray parts and runs written as DXF: 3D faces on the layer role of each part, in millimetres like every drawing of
the harness (the meshes are in metres). Drawing only: the geometry comes from `library`, `solid` and `brackets`.
"""
from drawingharness.shared.dxf import DxfDocument

MM = 1000.0


def solids_document(items, catalog, font, scale=MM):
    """A DXF document with the mesh of every item (`layer` role and `mesh`) as 3D faces."""
    doc = DxfDocument(catalog, font)
    for item in items:
        doc.mesh(item["layer"], item["mesh"], scale)
    return doc


def piece_dxf(piece, catalog, font):
    """One part of the library as its own DXF file content (bytes), as a parts library is kept: one file per part."""
    return solids_document([piece], catalog, font).to_bytes()
