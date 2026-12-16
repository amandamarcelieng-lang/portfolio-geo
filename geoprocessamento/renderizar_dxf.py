"""Renderiza um DXF em imagem de fundo branco, em alta resolução. Uso: python renderizar_dxf.py ARQ.dxf SAIDA.png [LARGURA_PX]"""
import sys, ezdxf, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy
doc = ezdxf.readfile(sys.argv[1]); W = int(sys.argv[3]) if len(sys.argv) > 3 else 3600
fig = plt.figure(figsize=(12, 12), dpi=W / 12); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK if False else ColorPolicy.COLOR)
Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=True)
fig.savefig(sys.argv[2], dpi=W / fig.get_figwidth(), facecolor="white"); print("ok")
