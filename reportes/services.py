from django.http import HttpResponse
from django.template.loader import get_template
from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from decimal import Decimal
from datetime import date, datetime
import io
import os
from calendar import monthrange
import matplotlib
matplotlib.use('Agg')  # Backend sin GUI
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
import tempfile
import time

from .models import ReporteGenerado


class ReporteService:
    def __init__(self, usuario):
        self.usuario = usuario
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
        self.temp_files = []  # Lista para rastrear archivos temporales
        # Definir paletas de colores distintivas
        self.colores_ingresos = [
            '#2E8B57',  # Verde mar
            '#32CD32',  # Verde lima
            '#228B22',  # Verde bosque
            '#00FF7F',  # Verde primavera
            '#98FB98',  # Verde pálido
            '#90EE90',  # Verde claro
            '#00FA9A',  # Verde medio primavera
            '#66CDAA'   # Aguamarina medio
        ]
        
        self.colores_gastos = [
            '#DC143C',  # Rojo carmesí
            '#FF6347',  # Tomate
            '#FF4500',  # Rojo naranja
            '#FF1493',  # Rosa profundo
            '#FF69B4',  # Rosa caliente
            '#CD5C5C',  # Rojo indio
            '#F08080',  # Salmón claro
            '#FA8072'   # Salmón
        ]
        
        self.colores_mixtos = [
            '#4169E1',  # Azul real
            '#FF6347',  # Tomate
            '#32CD32',  # Verde lima
            '#FFD700',  # Oro
            '#FF69B4',  # Rosa caliente
            '#00CED1',  # Turquesa oscuro
            '#FF8C00',  # Naranja oscuro
            '#9370DB'   # Violeta medio
        ]
    
    def cleanup_temp_files(self):
        """Limpiar archivos temporales"""
        for temp_file in self.temp_files:
            if os.path.exists(temp_file):
                try:
                    os.unlink(temp_file)
                except:
                    pass  # Ignorar errores de limpieza
        self.temp_files.clear()
    
    def setup_custom_styles(self):
        """Configurar estilos personalizados para el PDF"""
        # Estilo para el título principal
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#2c3e50')
        ))
        
        # Estilo para subtítulos
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            textColor=colors.HexColor('#34495e')
        ))
        
        # Estilo para texto normal
        self.styles.add(ParagraphStyle(
            name='CustomNormal',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6
        ))
    
    def generar_reporte_pdf(self, tipo_reporte, fecha_desde=None, fecha_hasta=None, 
                           categoria_id=None, incluir_graficos=True, parametros=None, tipo_categoria=None):
        """Generar reporte en PDF"""
        try:
            from transacciones.models import Transaccion, CategoriaTransaccion
            
            # GENERAR NOMBRE DE ARCHIVO PRIMERO - ANTES DE CREAR EL PDF
            nombre_archivo = self.generar_nombre_archivo(tipo_reporte, fecha_desde, fecha_hasta, categoria_id, tipo_categoria)
            
            # Crear buffer para el PDF
            buffer = io.BytesIO()
            
            # Crear documento PDF
            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Contenido del PDF
            story = []
            
            # Título del reporte
            titulo = self.get_titulo_reporte(tipo_reporte, fecha_desde, fecha_hasta, categoria_id, tipo_categoria)
            story.append(Paragraph(titulo, self.styles['CustomTitle']))
            story.append(Spacer(1, 20))
            
            # Información del usuario y fecha
            info_usuario = f"Usuario: {self.usuario.get_full_name() or self.usuario.username}"
            fecha_generacion = f"Fecha de generación: {timezone.now().strftime('%d/%m/%Y %H:%M')}"
            
            story.append(Paragraph(info_usuario, self.styles['CustomNormal']))
            story.append(Paragraph(fecha_generacion, self.styles['CustomNormal']))
            story.append(Spacer(1, 20))
            
            # Obtener datos de transacciones
            transacciones = self.get_transacciones_filtradas(
                fecha_desde, fecha_hasta, categoria_id, tipo_categoria
            )
            
            # Estadísticas generales
            story.extend(self.generar_seccion_estadisticas(transacciones, tipo_categoria))
            
            # Gráficos (si se solicitan)
            if incluir_graficos:
                story.extend(self.generar_graficos(transacciones, fecha_desde, fecha_hasta, tipo_categoria))
            
            # Tabla de transacciones
            if tipo_reporte in ['completo', 'periodo', 'categoria']:
                story.extend(self.generar_tabla_transacciones(transacciones))
            
            # Análisis por categorías
            story.extend(self.generar_analisis_categorias(transacciones, tipo_categoria))
            
            # Construir PDF
            doc.build(story)
            
            # Limpiar archivos temporales DESPUÉS de construir el PDF
            self.cleanup_temp_files()

            # Guardar archivo en el sistema usando el MISMO nombre
            buffer.seek(0)
            archivo_path = f'reportes/{self.usuario.id}/{nombre_archivo}'
            archivo_guardado = default_storage.save(archivo_path, ContentFile(buffer.getvalue()))

            # Guardar registro del reporte con el MISMO nombre
            reporte = ReporteGenerado.objects.create(
                usuario=self.usuario,
                tipo_reporte=tipo_reporte,
                nombre_archivo=nombre_archivo,  # USAR EL MISMO NOMBRE
                archivo_pdf=archivo_guardado,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                parametros=parametros or {}
            )

            # Preparar respuesta HTTP con el MISMO nombre
            buffer.seek(0)
            response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{nombre_archivo}"'

            return response
            
        except Exception as e:
            print(f"Error generando reporte PDF: {e}")
            import traceback
            traceback.print_exc()
            # Limpiar archivos temporales en caso de error
            self.cleanup_temp_files()
            return None
    
    def get_transacciones_filtradas(self, fecha_desde=None, fecha_hasta=None, categoria_id=None, tipo_categoria=None):
        """Obtener transacciones filtradas"""
        from transacciones.models import Transaccion
        
        # Mostrar todas las transacciones activas
        transacciones = Transaccion.objects.filter(activa=True)
        
        if fecha_desde:
            transacciones = transacciones.filter(fecha_transaccion__gte=fecha_desde)
        
        if fecha_hasta:
            transacciones = transacciones.filter(fecha_transaccion__lte=fecha_hasta)
        
        # Filtro mejorado por categoría y tipo
        if categoria_id:
            transacciones = transacciones.filter(categoria_id=categoria_id)
        elif tipo_categoria:
            # Filtrar por tipo de transacción (ingresos o gastos)
            transacciones = transacciones.filter(tipo=tipo_categoria)
        
        return transacciones.order_by('-fecha_transaccion')
    
    def generar_seccion_estadisticas(self, transacciones, tipo_categoria=None):
        """Generar sección de estadísticas"""
        from django.db.models import Sum
        
        story = []
        
        # Título de la sección
        if tipo_categoria:
            titulo_seccion = f"Resumen Ejecutivo - {tipo_categoria.title()}s"
        else:
            titulo_seccion = "Resumen Ejecutivo"
        
        story.append(Paragraph(titulo_seccion, self.styles['CustomHeading']))
        
        # Calcular estadísticas
        total_transacciones = transacciones.count()
        
        if tipo_categoria == 'ingreso':
            total_ingresos = transacciones.aggregate(total=Sum('monto_ves'))['total'] or Decimal('0')
            total_gastos = Decimal('0')
            balance = total_ingresos
        elif tipo_categoria == 'gasto':
            total_ingresos = Decimal('0')
            total_gastos = transacciones.aggregate(total=Sum('monto_ves'))['total'] or Decimal('0')
            balance = -total_gastos
        else:
            total_ingresos = transacciones.filter(tipo='ingreso').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            total_gastos = transacciones.filter(tipo='gasto').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            balance = total_ingresos - total_gastos
        
        # Crear tabla de estadísticas
        data = [['Concepto', 'Valor']]
        
        if tipo_categoria == 'ingreso':
            data.extend([
                ['Total de Transacciones', str(total_transacciones)],
                ['Total Ingresos', f'Bs. {total_ingresos:,.2f}'],
                ['Balance', f'Bs. {balance:,.2f}'],
            ])
        elif tipo_categoria == 'gasto':
            data.extend([
                ['Total de Transacciones', str(total_transacciones)],
                ['Total Gastos', f'Bs. {total_gastos:,.2f}'],
                ['Balance', f'Bs. {balance:,.2f}'],
            ])
        else:
            data.extend([
                ['Total de Transacciones', str(total_transacciones)],
                ['Total Ingresos', f'Bs. {total_ingresos:,.2f}'],
                ['Total Gastos', f'Bs. {total_gastos:,.2f}'],
                ['Balance', f'Bs. {balance:,.2f}'],
            ])
        
        table = Table(data, colWidths=[3*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
        ]))
        
        story.append(table)
        story.append(Spacer(1, 20))
        
        return story
    
    def crear_archivo_temporal_imagen(self):
        """Crear un archivo temporal para imagen y agregarlo a la lista de seguimiento"""
        temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        temp_file.close()
        self.temp_files.append(temp_file.name)
        return temp_file.name
    
    def generar_graficos(self, transacciones, fecha_desde=None, fecha_hasta=None, tipo_categoria=None):
        """Generar gráficos para el reporte con colores mejorados"""
        from django.db.models import Sum, Count
        
        story = []
        story.append(Paragraph("Análisis Gráfico", self.styles['CustomHeading']))
        
        # Configurar matplotlib para mejor visualización
        plt.rcParams['font.size'] = 11
        plt.rcParams['axes.titlesize'] = 14
        plt.rcParams['axes.labelsize'] = 12
        plt.rcParams['legend.fontsize'] = 10
        plt.rcParams['figure.facecolor'] = 'white'
        plt.rcParams['axes.facecolor'] = 'white'
        
        try:
            # 1. Gráfico por categorías (adaptado según el tipo)
            if tipo_categoria:
                # Solo mostrar gráfico del tipo seleccionado
                categorias_data = transacciones.values('categoria__nombre').annotate(
                    total=Sum('monto_ves')
                ).order_by('-total')[:8]
                
                if categorias_data:
                    labels = [item['categoria__nombre'] or 'Sin categoría' for item in categorias_data]
                    values = [float(item['total']) for item in categorias_data]
                    
                    fig, ax = plt.subplots(figsize=(10, 6))
                    
                    # Usar colores según el tipo
                    colors = self.colores_ingresos if tipo_categoria == 'ingreso' else self.colores_gastos
                    colors = colors[:len(labels)]
                    
                    wedges, texts, autotexts = ax.pie(
                        values, 
                        labels=labels, 
                        autopct='%1.1f%%',
                        colors=colors,
                        startangle=90,
                        textprops={'fontsize': 9, 'fontweight': 'bold'}
                    )
                    
                    # Mejorar legibilidad de los porcentajes
                    for autotext in autotexts:
                        autotext.set_color('white')
                        autotext.set_fontweight('bold')
                        autotext.set_fontsize(10)
                    
                    titulo_grafico = f'{tipo_categoria.title()}s por Categoría'
                    ax.set_title(titulo_grafico, fontsize=14, fontweight='bold', pad=20)
                    
                    plt.tight_layout()
                    
                    # Crear archivo temporal y guardarlo
                    temp_filename = self.crear_archivo_temporal_imagen()
                    plt.savefig(temp_filename, dpi=300, bbox_inches='tight', facecolor='white')
                    plt.close()
                    
                    # Agregar al PDF
                    img = Image(temp_filename, width=6*inch, height=3.5*inch)
                    story.append(img)
                    story.append(Spacer(1, 20))
                    
            else:
                # Gráfico combinado de ingresos y gastos
                categorias_data = transacciones.values('categoria__nombre', 'tipo').annotate(
                    total=Sum('monto_ves')
                ).order_by('-total')[:8]
                
                if categorias_data:
                    # Separar ingresos y gastos
                    ingresos_cat = [item for item in categorias_data if item['tipo'] == 'ingreso']
                    gastos_cat = [item for item in categorias_data if item['tipo'] == 'gasto']
                    
                    if ingresos_cat or gastos_cat:
                        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
                        fig.suptitle('Distribución por Categorías', fontsize=16, fontweight='bold')
                        
                        # Gráfico de ingresos
                        if ingresos_cat:
                            labels_ing = [item['categoria__nombre'] or 'Sin categoría' for item in ingresos_cat]
                            values_ing = [float(item['total']) for item in ingresos_cat]
                            
                            colors_ing = self.colores_ingresos[:len(labels_ing)]
                            
                            wedges, texts, autotexts = ax1.pie(
                                values_ing, 
                                labels=labels_ing, 
                                autopct='%1.1f%%',
                                colors=colors_ing,
                                startangle=90,
                                textprops={'fontsize': 9, 'fontweight': 'bold'}
                            )
                            
                            for autotext in autotexts:
                                autotext.set_color('white')
                                autotext.set_fontweight('bold')
                                autotext.set_fontsize(10)
                            
                            ax1.set_title('Ingresos por Categoría', fontsize=12, fontweight='bold', pad=20)
                        else:
                            ax1.text(0.5, 0.5, 'No hay datos de ingresos', ha='center', va='center', 
                                    fontsize=12, fontweight='bold')
                            ax1.set_title('Ingresos por Categoría', fontsize=12, fontweight='bold')
                        
                        # Gráfico de gastos
                        if gastos_cat:
                            labels_gas = [item['categoria__nombre'] or 'Sin categoría' for item in gastos_cat]
                            values_gas = [float(item['total']) for item in gastos_cat]
                            
                            colors_gas = self.colores_gastos[:len(labels_gas)]
                            
                            wedges, texts, autotexts = ax2.pie(
                                values_gas, 
                                labels=labels_gas, 
                                autopct='%1.1f%%',
                                colors=colors_gas,
                                startangle=90,
                                textprops={'fontsize': 9, 'fontweight': 'bold'}
                            )
                            
                            for autotext in autotexts:
                                autotext.set_color('white')
                                autotext.set_fontweight('bold')
                                autotext.set_fontsize(10)
                            
                            ax2.set_title('Gastos por Categoría', fontsize=12, fontweight='bold', pad=20)
                        else:
                            ax2.text(0.5, 0.5, 'No hay datos de gastos', ha='center', va='center',
                                    fontsize=12, fontweight='bold')
                            ax2.set_title('Gastos por Categoría', fontsize=12, fontweight='bold')
                        
                        plt.tight_layout()
                        
                        # Crear archivo temporal y guardarlo
                        temp_filename = self.crear_archivo_temporal_imagen()
                        plt.savefig(temp_filename, dpi=300, bbox_inches='tight', facecolor='white')
                        plt.close()
                        
                        # Agregar al PDF
                        img = Image(temp_filename, width=7*inch, height=3*inch)
                        story.append(img)
                        story.append(Spacer(1, 20))
            
            # 2. Gráfico de tendencia temporal
            if transacciones.count() > 5:
                # Agrupar por mes
                transacciones_por_mes = {}
                for transaccion in transacciones:
                    mes_key = transaccion.fecha_transaccion.strftime('%Y-%m')
                    if mes_key not in transacciones_por_mes:
                        transacciones_por_mes[mes_key] = {'ingresos': 0, 'gastos': 0, 'total': 0}
                    
                    monto = float(transaccion.monto_ves)
                    if transaccion.tipo == 'ingreso':
                        transacciones_por_mes[mes_key]['ingresos'] += monto
                    else:
                        transacciones_por_mes[mes_key]['gastos'] += monto
                    transacciones_por_mes[mes_key]['total'] += monto
                
                if len(transacciones_por_mes) > 1:
                    meses = sorted(transacciones_por_mes.keys())
                    
                    if tipo_categoria:
                        # Gráfico simple para un solo tipo
                        valores_mes = [transacciones_por_mes[mes][f'{tipo_categoria}s'] for mes in meses]
                        
                        fig, ax = plt.subplots(figsize=(12, 5))
                        
                        color = '#2E8B57' if tipo_categoria == 'ingreso' else '#DC143C'
                        bars = ax.bar(range(len(meses)), valores_mes, color=color, alpha=0.8, 
                                     edgecolor='black', linewidth=0.5)
                        
                        # Agregar valores en las barras
                        for bar in bars:
                            height = bar.get_height()
                            if height > 0:
                                ax.text(bar.get_x() + bar.get_width()/2., height + max(valores_mes) * 0.01,
                                       f'{height:,.0f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
                        
                        ax.set_xlabel('Período', fontsize=12, fontweight='bold')
                        ax.set_ylabel('Monto (Bs.)', fontsize=12, fontweight='bold')
                        ax.set_title(f'Tendencia de {tipo_categoria.title()}s por Mes', fontsize=14, fontweight='bold', pad=20)
                        ax.set_xticks(range(len(meses)))
                        ax.set_xticklabels([datetime.strptime(mes, '%Y-%m').strftime('%b %Y') for mes in meses], 
                                          rotation=45, ha='right')
                        ax.grid(True, alpha=0.3, linestyle='--')
                        ax.set_facecolor('#f8f9fa')
                        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x:,.0f}'))
                        
                    else:
                        # Gráfico combinado
                        ingresos_mes = [transacciones_por_mes[mes]['ingresos'] for mes in meses]
                        gastos_mes = [transacciones_por_mes[mes]['gastos'] for mes in meses]
                        
                        fig, ax = plt.subplots(figsize=(12, 6))
                        
                        x = range(len(meses))
                        width = 0.35
                        
                        bars1 = ax.bar([i - width/2 for i in x], ingresos_mes, width, 
                                      label='Ingresos', color='#2E8B57', alpha=0.8, edgecolor='black', linewidth=0.5)
                        bars2 = ax.bar([i + width/2 for i in x], gastos_mes, width, 
                                      label='Gastos', color='#DC143C', alpha=0.8, edgecolor='black', linewidth=0.5)
                        
                        # Agregar valores en las barras
                        for bar in bars1:
                            height = bar.get_height()
                            if height > 0:
                                ax.text(bar.get_x() + bar.get_width()/2., height + max(ingresos_mes + gastos_mes) * 0.01,
                                       f'{height:,.0f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
                        
                        for bar in bars2:
                            height = bar.get_height()
                            if height > 0:
                                ax.text(bar.get_x() + bar.get_width()/2., height + max(ingresos_mes + gastos_mes) * 0.01,
                                       f'{height:,.0f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
                        
                        ax.set_xlabel('Período', fontsize=12, fontweight='bold')
                        ax.set_ylabel('Monto (Bs.)', fontsize=12, fontweight='bold')
                        ax.set_title('Tendencia de Ingresos y Gastos por Mes', fontsize=14, fontweight='bold', pad=20)
                        ax.set_xticks(x)
                        ax.set_xticklabels([datetime.strptime(mes, '%Y-%m').strftime('%b %Y') for mes in meses], 
                                          rotation=45, ha='right')
                        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
                        ax.grid(True, alpha=0.3, linestyle='--')
                        ax.set_facecolor('#f8f9fa')
                        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x:,.0f}'))
                    
                    plt.tight_layout()
                    
                    # Crear archivo temporal y guardarlo
                    temp_filename = self.crear_archivo_temporal_imagen()
                    plt.savefig(temp_filename, dpi=300, bbox_inches='tight', facecolor='white')
                    plt.close()
                    
                    # Agregar al PDF
                    img = Image(temp_filename, width=7*inch, height=3.5*inch)
                    story.append(img)
                    story.append(Spacer(1, 20))
        
        except Exception as e:
            print(f"Error generando gráficos: {e}")
            story.append(Paragraph(
                "Los gráficos no pudieron ser generados. Los datos están disponibles en las tablas siguientes.",
                self.styles['CustomNormal']
            ))
            story.append(Spacer(1, 20))
        
        return story
    
    def generar_tabla_transacciones(self, transacciones):
        """Generar tabla detallada de transacciones"""
        story = []
        
        story.append(Paragraph("Detalle de Transacciones", self.styles['CustomHeading']))
        
        if not transacciones.exists():
            story.append(Paragraph("No hay transacciones para mostrar.", self.styles['CustomNormal']))
            return story
        
        # Encabezados de la tabla
        data = [['Fecha', 'Tipo', 'Categoría', 'Descripción', 'Monto']]
        
        # Agregar transacciones (máximo 50 para evitar PDFs muy largos)
        for transaccion in transacciones[:50]:
            data.append([
                transaccion.fecha_transaccion.strftime('%d/%m/%Y'),
                'Ingreso' if transaccion.tipo == 'ingreso' else 'Gasto',
                transaccion.categoria.nombre if transaccion.categoria else 'Sin categoría',
                transaccion.descripcion[:30] + '...' if len(transaccion.descripcion) > 30 else transaccion.descripcion,
                f'Bs. {transaccion.monto_ves:,.2f}'
            ])
        
        # Crear tabla
        table = Table(data, colWidths=[1*inch, 1*inch, 1.5*inch, 2*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        story.append(table)
        story.append(Spacer(1, 20))
        
        if transacciones.count() > 50:
            story.append(Paragraph(
                f"Nota: Se muestran las primeras 50 transacciones de un total de {transacciones.count()}.",
                self.styles['CustomNormal']
            ))
            story.append(Spacer(1, 10))
        
        return story
    
    def generar_analisis_categorias(self, transacciones, tipo_categoria=None):
        """Generar análisis por categorías"""
        from django.db.models import Sum, Count
        
        story = []
        
        story.append(Paragraph("Análisis por Categorías", self.styles['CustomHeading']))
        
        if tipo_categoria == 'ingreso':
            # Solo análisis de ingresos
            ingresos_categoria = transacciones.values(
                'categoria__nombre'
            ).annotate(
                total=Sum('monto_ves'),
                cantidad=Count('id')
            ).order_by('-total')[:10]
            
            if ingresos_categoria:
                story.append(Paragraph("Top 10 Categorías de Ingresos", self.styles['Heading3']))
                
                data = [['Categoría', 'Cantidad', 'Total']]
                for item in ingresos_categoria:
                    data.append([
                        item['categoria__nombre'] or 'Sin categoría',
                        str(item['cantidad']),
                        f"Bs. {item['total']:,.2f}"
                    ])
                
                table = Table(data, colWidths=[3*inch, 1*inch, 2*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                story.append(table)
                story.append(Spacer(1, 15))
        
        elif tipo_categoria == 'gasto':
            # Solo análisis de gastos
            gastos_categoria = transacciones.values(
                'categoria__nombre'
            ).annotate(
                total=Sum('monto_ves'),
                cantidad=Count('id')
            ).order_by('-total')[:10]
            
            if gastos_categoria:
                story.append(Paragraph("Top 10 Categorías de Gastos", self.styles['Heading3']))
                
                data = [['Categoría', 'Cantidad', 'Total']]
                for item in gastos_categoria:
                    data.append([
                        item['categoria__nombre'] or 'Sin categoría',
                        str(item['cantidad']),
                        f"Bs. {item['total']:,.2f}"
                    ])
                
                table = Table(data, colWidths=[3*inch, 1*inch, 2*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.mistyrose),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                story.append(table)
                story.append(Spacer(1, 20))
        
        else:
            # Análisis completo (ingresos y gastos)
            # Análisis de ingresos por categoría
            ingresos_categoria = transacciones.filter(tipo='ingreso').values(
                'categoria__nombre'
            ).annotate(
                total=Sum('monto_ves'),
                cantidad=Count('id')
            ).order_by('-total')[:10]
            
            if ingresos_categoria:
                story.append(Paragraph("Top 10 Categorías de Ingresos", self.styles['Heading3']))
                
                data = [['Categoría', 'Cantidad', 'Total']]
                for item in ingresos_categoria:
                    data.append([
                        item['categoria__nombre'] or 'Sin categoría',
                        str(item['cantidad']),
                        f"Bs. {item['total']:,.2f}"
                    ])
                
                table = Table(data, colWidths=[3*inch, 1*inch, 2*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                story.append(table)
                story.append(Spacer(1, 15))
            
            # Análisis de gastos por categoría
            gastos_categoria = transacciones.filter(tipo='gasto').values(
                'categoria__nombre'
            ).annotate(
                total=Sum('monto_ves'),
                cantidad=Count('id')
            ).order_by('-total')[:10]
            
            if gastos_categoria:
                story.append(Paragraph("Top 10 Categorías de Gastos", self.styles['Heading3']))
                
                data = [['Categoría', 'Cantidad', 'Total']]
                for item in gastos_categoria:
                    data.append([
                        item['categoria__nombre'] or 'Sin categoría',
                        str(item['cantidad']),
                        f"Bs. {item['total']:,.2f}"
                    ])
                
                table = Table(data, colWidths=[3*inch, 1*inch, 2*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.mistyrose),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                story.append(table)
                story.append(Spacer(1, 20))
        
        return story
    
    def get_titulo_reporte(self, tipo_reporte, fecha_desde=None, fecha_hasta=None, categoria_id=None, tipo_categoria=None):
        """Generar título del reporte"""
        titulos = {
            'mensual': 'Reporte Mensual de Transacciones',
            'anual': 'Reporte Anual de Transacciones',
            'categoria': 'Reporte por Categoría',
            'periodo': 'Reporte por Período',
            'completo': 'Reporte Completo de Transacciones',
        }
        
        titulo = titulos.get(tipo_reporte, 'Reporte de Transacciones')
        
        # Agregar información específica del tipo de categoría
        if tipo_categoria:
            titulo += f" - {tipo_categoria.title()}s"
        elif categoria_id:
            try:
                from transacciones.models import CategoriaTransaccion
                categoria = CategoriaTransaccion.objects.get(id=categoria_id)
                titulo += f" - {categoria.nombre}"
            except:
                pass
        
        if fecha_desde and fecha_hasta:
            titulo += f"<br/>Del {fecha_desde.strftime('%d/%m/%Y')} al {fecha_hasta.strftime('%d/%m/%Y')}"
        elif fecha_desde:
            titulo += f"<br/>Desde el {fecha_desde.strftime('%d/%m/%Y')}"
        elif fecha_hasta:
            titulo += f"<br/>Hasta el {fecha_hasta.strftime('%d/%m/%Y')}"
        
        return titulo
    
    def generar_nombre_archivo(self, tipo_reporte, fecha_desde=None, fecha_hasta=None, categoria_id=None, tipo_categoria=None):
        """Generar nombre del archivo PDF con formato descriptivo y legible"""
        fecha_actual = timezone.now()
        fecha_str = fecha_actual.strftime('%Y-%m-%d')
        hora_str = fecha_actual.strftime('%H-%M')
        
        # Mapear tipos de reporte a nombres descriptivos
        tipos_nombres = {
            'mensual': 'Reporte_Mensual',
            'anual': 'Reporte_Anual', 
            'categoria': 'Reporte_Categoria',
            'periodo': 'Reporte_Periodo',
            'completo': 'Reporte_Completo',
        }
        
        nombre_base = tipos_nombres.get(tipo_reporte, 'Reporte')
        
        # Agregar información específica del filtro
        info_adicional = ""
        if tipo_categoria:
            info_adicional = f"_{tipo_categoria.title()}s"
        elif categoria_id:
            try:
                from transacciones.models import CategoriaTransaccion
                categoria = CategoriaTransaccion.objects.get(id=categoria_id)
                # Limpiar nombre de categoría para usar en archivo
                nombre_categoria = categoria.nombre.replace(' ', '_').replace('/', '-')
                info_adicional = f"_{nombre_categoria}"
            except:
                pass
        
        # Agregar información de fechas si es relevante
        fecha_info = ""
        if fecha_desde and fecha_hasta:
            fecha_info = f"_{fecha_desde.strftime('%Y%m%d')}-{fecha_hasta.strftime('%Y%m%d')}"
        elif fecha_desde:
            fecha_info = f"_desde_{fecha_desde.strftime('%Y%m%d')}"
        elif fecha_hasta:
            fecha_info = f"_hasta_{fecha_hasta.strftime('%Y%m%d')}"
        
        # Formato final: TipoReporte_InfoAdicional_FechaInfo_YYYY-MM-DD_HH-MM.pdf
        nombre_completo = f"{nombre_base}_{fecha_str}.pdf"
        
        return nombre_completo
