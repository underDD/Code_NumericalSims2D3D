"""Une los TXT y representa los mapas. Requiere numpy, scipy y matplotlib.

Uso (con los archivos junto al script): python unir_y_plotear.py
O bien: python unir_y_plotear.py archivo1.txt archivo2.txt --salida resultados
Sigma se expresa en celdas de la malla (Gini y excitacion), no en unidades fisicas.
"""
from pathlib import Path
import argparse
import numpy as np
import matplotlib.pyplot as plt
from scipy.ndimage import gaussian_filter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archivos', nargs='*', type=Path)
    parser.add_argument('--salida', type=Path, default=Path('.'))
    parser.add_argument('--sigma', type=float, default=1.5)
    args = parser.parse_args()
    archivos = args.archivos or [
        Path('3D_GNAmap_cube_SW_rho600_l1.00_mean.txt'),
        Path('3D_GNAmap_cube_SW_rho600_l1.00_sim0_ch0_till50_1.txt')]
    args.salida.mkdir(parents=True, exist_ok=True)
    tablas = [np.atleast_1d(np.genfromtxt(p, names=True)) for p in archivos]
    columnas = tablas[0].dtype.names
    if any(t.dtype.names != columnas for t in tablas):
        raise ValueError('Las columnas de los archivos no coinciden.')
    datos = np.concatenate(tablas)
    datos.sort(order=['MAX_EXC_WEIGHT', 'Gini'])
    np.savetxt(args.salida / 'datos_unidos.txt',
               np.column_stack([datos[c] for c in columnas]),
               delimiter='\t', header='\t'.join(columnas), comments='', fmt='%.17g')

    # Los Gini de las dos simulaciones no coinciden exactamente.
    # Interpolar cada fila de excitacion al mismo eje x, sin extrapolar.
    excitaciones = np.unique(datos['MAX_EXC_WEIGHT'])
    n_gini = max(np.count_nonzero(datos['MAX_EXC_WEIGHT'] == e)
                 for e in excitaciones)
    gini = np.linspace(datos['Gini'].min(), datos['Gini'].max(), n_gini)

    def crear_mapa(columna):
        z = np.full((len(excitaciones), len(gini)), np.nan)
        for i, exc in enumerate(excitaciones):
            fila = datos[datos['MAX_EXC_WEIGHT'] == exc]
            x, inv = np.unique(fila['Gini'], return_inverse=True)
            # Si hay coordenadas duplicadas, promediarlas solo para graficar.
            valores = np.bincount(inv, weights=fila[columna]) / np.bincount(inv)
            z[i] = np.interp(gini, x, valores, left=np.nan, right=np.nan)
        return z

    altura = crear_mapa('mean_peaks_height')
    fano = crear_mapa('fano_factor')
    # Convolucion normalizada para que los NaN de los bordes no contaminen.
    validos = np.isfinite(altura)
    pesos = gaussian_filter(validos.astype(float), sigma=args.sigma, mode='nearest')
    numerador = gaussian_filter(np.where(validos, altura, 0.0),
                                sigma=args.sigma, mode='nearest')
    suavizado = np.divide(numerador, pesos, out=np.full_like(altura, np.nan),
                         where=pesos > 1e-12)
    suavizado[~validos] = np.nan

    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False,
                         'axes.spines.right': False})
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), constrained_layout=True)
    for ax, z, titulo, etiqueta in zip(
            axes, [altura, fano], ['Altura media de los picos', 'Factor de Fano'],
            ['mean_peaks_height', 'fano_factor']):
        mapa = ax.pcolormesh(gini, excitaciones, z, cmap='viridis', shading='nearest',
                             vmin=0)
        fig.colorbar(mapa, ax=ax, label=etiqueta, pad=0.02)
        ax.set(xlabel='Gini', ylabel=r'Excitación $g_E$', title=titulo,
               xlim=(gini.min(), gini.max()),
               ylim=(excitaciones.min(), excitaciones.max()))
    niveles = np.arange(0.1, 1.0, 0.1)
    curvas = axes[1].contour(gini, excitaciones, suavizado, levels=niveles,
                            colors='white', linewidths=0.9)
    axes[1].clabel(curvas, inline=True, fontsize=8, fmt='%.1f')
    axes[1].set_title('Factor de Fano\n'
                      rf'Isolíneas de altura media: $\sigma={args.sigma:g}$ celdas')
    fig.savefig(args.salida / 'mapas_gini_excitacion.png', dpi=220)
    fig.savefig(args.salida / 'mapas_gini_excitacion.pdf')
    print(f'{len(datos)} filas unidas; malla: {len(excitaciones)} × {len(gini)}.')
    plt.show()


if __name__ == '__main__':
    main()
