import requests
from decimal import Decimal
from django.conf import settings
from .models import TasaCambio
import logging
import json
from bs4 import BeautifulSoup
import re
from datetime import datetime

logger = logging.getLogger(__name__)

class TasaCambioService:
    """Servicio para obtener y actualizar tasas de cambio"""
    
    @classmethod
    def actualizar_tasas_desde_api(cls):
        """Actualiza las tasas de cambio desde APIs confiables"""
        try:
            # Intentar primero con la API del BCV (método web scraping)
            resultado = cls.obtener_tasas_bcv()
            if resultado['success']:
                tasas_actualizadas = []
                
                # Actualizar USD
                if 'USD' in resultado['tasas']:
                    tasa_usd_a_ves = resultado['tasas']['USD']
                    tasa_obj, created = TasaCambio.objects.update_or_create(
                        divisa='USD',
                        defaults={'tasa_ves': tasa_usd_a_ves}
                    )
                    tasas_actualizadas.append(f"USD: {tasa_usd_a_ves}")
                
                # Actualizar EUR
                if 'EUR' in resultado['tasas']:
                    tasa_eur_a_ves = resultado['tasas']['EUR']
                    tasa_obj, created = TasaCambio.objects.update_or_create(
                        divisa='EUR',
                        defaults={'tasa_ves': tasa_eur_a_ves}
                    )
                    tasas_actualizadas.append(f"EUR: {tasa_eur_a_ves}")
                
                logger.info(f"Tasas actualizadas desde BCV: {', '.join(tasas_actualizadas)}")
                return True
            else:
                logger.error(f"Error al obtener tasas del BCV: {resultado['error']}")
                return cls.actualizar_tasas_desde_api_alternativa()
                
        except Exception as e:
            logger.error(f"Error inesperado al actualizar tasas desde BCV: {e}")
            return cls.actualizar_tasas_desde_api_alternativa()
    
    @classmethod
    def obtener_tasas_bcv(cls):
        """Obtiene las tasas directamente del sitio web del BCV mediante web scraping"""
        try:
            # URL del Banco Central de Venezuela
            url = "http://www.bcv.org.ve/"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml',
                'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            }
            
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            
            # Usar BeautifulSoup para analizar el HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Buscar los contenedores de tasas de cambio
            tasas = {}
            
            # Buscar el contenedor del dólar
            dolar_div = soup.find('div', id='dolar')
            if dolar_div:
                valor_text = dolar_div.find('strong').text.strip()
                # Limpiar y convertir a decimal
                valor_text = re.sub(r'[^\d,]', '', valor_text).replace(',', '.')
                tasas['USD'] = Decimal(valor_text)
            
            # Buscar el contenedor del euro
            euro_div = soup.find('div', id='euro')
            if euro_div:
                valor_text = euro_div.find('strong').text.strip()
                # Limpiar y convertir a decimal
                valor_text = re.sub(r'[^\d,]', '', valor_text).replace(',', '.')
                tasas['EUR'] = Decimal(valor_text)
            
            if 'USD' in tasas and 'EUR' in tasas:
                return {
                    'success': True,
                    'tasas': tasas,
                    'fecha': datetime.now().strftime('%Y-%m-%d')
                }
            else:
                return {
                    'success': False,
                    'error': 'No se encontraron todas las tasas en el sitio del BCV'
                }
                
        except requests.RequestException as e:
            logger.error(f"Error de conexión al BCV: {e}")
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error al procesar datos del BCV: {e}")
            return {'success': False, 'error': str(e)}
    
    @classmethod
    def actualizar_tasas_desde_api_alternativa(cls):
        """Actualiza las tasas de cambio desde una API alternativa"""
        try:
            # Usar API de Monitor Dólar Venezuela (API pública)
            url = "https://monitordolarvenezuela.com/api"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            tasas_actualizadas = []
            
            # Buscar la tasa del BCV en los datos
            if 'bcv' in data:
                # Actualizar USD
                tasa_usd = Decimal(str(data['bcv']['dollar']).replace(',', '.'))
                tasa_obj, created = TasaCambio.objects.update_or_create(
                    divisa='USD',
                    defaults={'tasa_ves': tasa_usd}
                )
                tasas_actualizadas.append(f"USD: {tasa_usd}")
                
                # Actualizar EUR
                tasa_eur = Decimal(str(data['bcv']['euro']).replace(',', '.'))
                tasa_obj, created = TasaCambio.objects.update_or_create(
                    divisa='EUR',
                    defaults={'tasa_ves': tasa_eur}
                )
                tasas_actualizadas.append(f"EUR: {tasa_eur}")
                
                logger.info(f"Tasas actualizadas desde Monitor Dólar Venezuela: {', '.join(tasas_actualizadas)}")
                return True
            else:
                logger.error("No se encontraron tasas del BCV en Monitor Dólar Venezuela")
                return cls.actualizar_tasas_desde_api_secundaria()
            
        except requests.RequestException as e:
            logger.error(f"Error al obtener tasas de Monitor Dólar Venezuela: {e}")
            return cls.actualizar_tasas_desde_api_secundaria()
        except Exception as e:
            logger.error(f"Error inesperado al actualizar tasas desde API alternativa: {e}")
            return cls.actualizar_tasas_desde_api_secundaria()
    
    @classmethod
    def actualizar_tasas_desde_api_secundaria(cls):
        """Actualiza las tasas de cambio desde una API secundaria"""
        try:
            # Usar API de ExchangeRate-API como respaldo
            response = requests.get(
                "https://api.exchangerate-api.com/v4/latest/USD", 
                timeout=15,
                verify=True
            )
            response.raise_for_status()
            data = response.json()
            
            tasas_actualizadas = []
            
            # Obtener tasa VES por USD
            if 'rates' in data and 'VES' in data['rates']:
                tasa_usd_a_ves = Decimal(str(data['rates']['VES']))
                
                # Actualizar USD
                tasa_obj, created = TasaCambio.objects.update_or_create(
                    divisa='USD',
                    defaults={'tasa_ves': tasa_usd_a_ves}
                )
                tasas_actualizadas.append(f"USD: {tasa_usd_a_ves}")
                
                # Calcular EUR basado en USD
                if 'EUR' in data['rates']:
                    eur_to_usd = Decimal(str(data['rates']['EUR']))
                    # 1 EUR = X USD, entonces 1 EUR = X * tasa_usd_a_ves VES
                    tasa_eur_a_ves = (Decimal('1') / eur_to_usd) * tasa_usd_a_ves
                    
                    tasa_obj, created = TasaCambio.objects.update_or_create(
                        divisa='EUR',
                        defaults={'tasa_ves': tasa_eur_a_ves}
                    )
                    tasas_actualizadas.append(f"EUR: {tasa_eur_a_ves}")
                
                logger.info(f"Tasas actualizadas desde ExchangeRate-API: {', '.join(tasas_actualizadas)}")
                return True
            else:
                logger.error("No se encontró la tasa VES en la respuesta de ExchangeRate-API")
                return cls.actualizar_tasas_fallback()
                
        except requests.RequestException as e:
            logger.error(f"Error al obtener tasas de ExchangeRate-API: {e}")
            return cls.actualizar_tasas_fallback()
        except Exception as e:
            logger.error(f"Error inesperado al actualizar tasas desde API secundaria: {e}")
            return cls.actualizar_tasas_fallback()
    
    @classmethod
    def actualizar_tasas_fallback(cls):
        """Método de respaldo para actualizar tasas con valores predeterminados actualizados"""
        try:
            # Tasas aproximadas actuales (junio 2025)
            tasas_fallback = [
                {'divisa': 'USD', 'tasa_ves': Decimal('50.00')},  # Valor aproximado
                {'divisa': 'EUR', 'tasa_ves': Decimal('54.00')},  # Valor aproximado
            ]
            
            tasas_actualizadas = []
            
            for tasa_data in tasas_fallback:
                tasa_obj, created = TasaCambio.objects.update_or_create(
                    divisa=tasa_data['divisa'],
                    defaults={'tasa_ves': tasa_data['tasa_ves']}
                )
                tasas_actualizadas.append(f"{tasa_data['divisa']}: {tasa_data['tasa_ves']}")
            
            logger.info(f"Tasas actualizadas con valores fallback: {', '.join(tasas_actualizadas)}")
            return True
            
        except Exception as e:
            logger.error(f"Error al actualizar tasas fallback: {e}")
            return False
    
    @classmethod
    def obtener_tasa_ves(cls, divisa):
        """Obtiene la tasa de cambio a VES para una divisa específica"""
        if divisa == 'VES':
            return Decimal('1')
        
        try:
            tasa = TasaCambio.objects.get(divisa=divisa)
            return tasa.tasa_ves
        except TasaCambio.DoesNotExist:
            # Si no existe la tasa, intentar actualizar desde API
            cls.actualizar_tasas_desde_api()
            try:
                tasa = TasaCambio.objects.get(divisa=divisa)
                return tasa.tasa_ves
            except TasaCambio.DoesNotExist:
                # Fallback: usar tasas predeterminadas
                tasas_fallback = {
                    'USD': Decimal('50.00'),
                    'EUR': Decimal('54.00'),
                }
                return tasas_fallback.get(divisa, Decimal('1'))
    
    @classmethod
    def convertir_a_ves(cls, monto, divisa):
        """Convierte un monto de cualquier divisa a VES"""
        tasa = cls.obtener_tasa_ves(divisa)
        return monto * tasa
    
    @classmethod
    def actualizar_tasas_automaticamente(cls):
        """Método para actualizar tasas automáticamente y devolver resultado formateado"""
        try:
            resultado = cls.actualizar_tasas_desde_api()
            
            if resultado:
                tasas = TasaCambio.objects.all()
                return {
                    'success': True,
                    'message': 'Tasas actualizadas exitosamente',
                    'actualizadas': tasas.count()
                }
            else:
                return {
                    'success': False,
                    'message': 'No se pudieron actualizar las tasas de cambio'
                }
        except Exception as e:
            logger.error(f"Error en actualización automática: {e}")
            return {
                'success': False,
                'message': f'Error: {str(e)}'
            }
