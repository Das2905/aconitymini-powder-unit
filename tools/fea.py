"""Linear-elastic FEA of one CAD solid: gmsh tetra mesh -> scikit-fem P2 tetrahedra -> static solve.

    mt = mesh(shape, h_mm, path)                         # build123d shape in mm -> MeshTet in metres
    r = static(mt, mat, fixed, loads, gravity=None, dT=0.0)

fixed(x) and Load.select(x) take points as a (3, N) array in metres. A Load is a total force (N) spread as a uniform
traction over the selected boundary facets. dT applies a uniform temperature change (K) through the thermal
expansion coefficient of the material. Stresses are von Mises per element (max over the quadrature points), Pa.
"""
from dataclasses import dataclass

import gmsh
import meshio
import numpy as np
from build123d import export_step
from skfem import (Basis, ElementTetP0, ElementTetP2, ElementVector, FacetBasis, LinearForm, MeshTet, asm, condense,
                   solve)
from skfem.helpers import div
from skfem.models.elasticity import lame_parameters, linear_elasticity


@dataclass
class Material:
    name: str
    E: float        # Pa
    nu: float
    rho: float      # kg/m3
    Sy: float       # Pa, yield (0.2 %) or, for PLA, tensile strength
    alpha: float    # 1/K
    source: str = ""


# datasheet-typical values, ASSUMED (no coupon tests were made)
PLA = Material("PLA, FDM printed", 3.5e9, 0.36, 1240, 50e6, 68e-6, "typical FDM datasheet, in-plane, room temperature")
SS316L = Material("316L, PBF-LB/M as built", 193e9, 0.30, 7980, 450e6, 16.5e-6,
                  "typical PBF-LB/M 316L datasheet; alpha = mean 20-200 C")


@dataclass
class Load:
    select: object
    force: tuple
    name: str = ""


def mesh(shape, h, path, hmin_ratio=3.0, curvature=12):
    step = path.replace(".msh", ".step")
    export_step(shape, step)
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("m"); gmsh.model.occ.importShapes(step); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", h / hmin_ratio)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", curvature)
    gmsh.option.setNumber("Mesh.Algorithm3D", 10)
    gmsh.model.mesh.generate(3)
    try:
        gmsh.model.mesh.optimize("Netgen")
    except Exception:
        pass
    gmsh.write(path); gmsh.finalize()
    m = meshio.read(path); tets = m.cells_dict["tetra"]
    used = np.unique(tets); remap = -np.ones(len(m.points), int); remap[used] = np.arange(len(used))
    return MeshTet(m.points[used].T * 1e-3, remap[tets].T)


def static(mt, mat, fixed, loads=(), gravity=None, dT=0.0):
    ib = Basis(mt, ElementVector(ElementTetP2()), intorder=4)
    lam, mu = lame_parameters(mat.E, mat.nu)
    K = asm(linear_elasticity(lam, mu), ib)
    f = np.zeros(K.shape[0])
    for L in loads:
        fb = FacetBasis(mt, ib.elem, facets=mt.facets_satisfying(L.select, boundaries_only=True), intorder=4)
        area = float(asm(LinearForm(lambda v, w: 1.0 + 0 * v), FacetBasis(mt, ElementTetP0(), facets=fb.find)).sum())
        if area <= 0:
            raise ValueError(f"load '{L.name}': no boundary facets selected")
        t = np.array(L.force, float) / area
        f += asm(LinearForm(lambda v, w: t[0] * v[0] + t[1] * v[1] + t[2] * v[2]), fb)
    if gravity is not None:
        g = np.array(gravity, float) * mat.rho
        f += asm(LinearForm(lambda v, w: g[0] * v[0] + g[1] * v[1] + g[2] * v[2]), ib)
    beta = (3 * lam + 2 * mu) * mat.alpha * dT
    if dT:
        f += asm(LinearForm(lambda v, w: beta * div(v)), ib)
    D = ib.get_dofs(fixed).all() if callable(fixed) else np.asarray(fixed)
    if len(D) == 0:
        raise ValueError("no fixed dofs selected")
    u = solve(*condense(K, f, D=D))
    du = ib.interpolate(u).grad
    eps = 0.5 * (du + np.transpose(du, (1, 0, 2, 3))); tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
    sig = 2 * mu * eps
    for i in range(3):
        sig[i, i] = sig[i, i] + lam * tr - beta
    vm = np.sqrt(0.5 * ((sig[0, 0] - sig[1, 1]) ** 2 + (sig[1, 1] - sig[2, 2]) ** 2 + (sig[2, 2] - sig[0, 0]) ** 2)
                 + 3 * (sig[0, 1] ** 2 + sig[1, 2] ** 2 + sig[0, 2] ** 2)).max(axis=1)
    res = K @ u - f
    reaction = [float(res[ib.nodal_dofs[i]].sum() + res[ib.edge_dofs[i]].sum()) for i in range(3)]
    return dict(disp=u[ib.nodal_dofs], vm=vm, ndof=int(K.shape[0]), nel=int(mt.t.shape[1]), basis=ib,
                reaction_N=[round(v, 3) for v in reaction])


def point_dofs(mt, pts_m, comps):
    """dofs of the mesh nodes nearest to the given points (m), for the listed components: a minimal (3-2-1) support.
    The basis is rebuilt the same way as in static(), so the dof numbers match."""
    ib = Basis(mt, ElementVector(ElementTetP2()), intorder=4)
    out = []
    for p, cs in zip(pts_m, comps):
        n = int(np.argmin(np.linalg.norm(mt.p - np.asarray(p)[:, None], axis=0)))
        out += [ib.nodal_dofs[c, n] for c in cs]
    return np.array(out)
