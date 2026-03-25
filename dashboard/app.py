"""Dashboard operativo con Streamlit."""

import json
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# Configuración
API_BASE = "http://localhost:8000/api/v1"

st.set_page_config(
    page_title="Agente Logístico - Dashboard",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)


def api_get(endpoint: str, params: dict = None):
    """GET request al API."""
    try:
        r = requests.get(f"{API_BASE}{endpoint}", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Error conectando al API: {e}")
        return None


def api_post(endpoint: str, json_data=None, files=None):
    """POST request al API."""
    try:
        r = requests.post(f"{API_BASE}{endpoint}", json=json_data, files=files, timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Error: {e}")
        return None


# ==================== Sidebar ====================

st.sidebar.title("📦 Agente Logístico")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navegación",
    [
        "🏠 Vista Operativa",
        "📊 Performance",
        "📤 Cargar Deliveries",
        "📥 Cargar Demanda",
        "🔄 Ejecutar Matching",
        "📞 Contactar Deliveries",
    ],
)

fecha_sel = st.sidebar.date_input("Fecha operativa", value=date.today())

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**v0.1.0** - MVP Reglas y Excel\n\n"
    "Sistema de dispatch inteligente\n"
    "para repartidores third-party"
)


# ==================== Vista Operativa ====================

if page == "🏠 Vista Operativa":
    st.title("Vista Operativa")
    st.markdown(f"**Fecha:** {fecha_sel}")

    data = api_get("/dashboard/summary", {"fecha": str(fecha_sel)})

    if data:
        # KPIs principales
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Comunas Sobrecargadas", data["total_comunas_sobrecargadas"])
        col2.metric("Paquetes Excedentes", data["total_paquetes_excedentes"])
        col3.metric("Deliveries Contactados", data["total_deliveries_contactados"])
        col4.metric("Asignaciones Confirmadas", data["total_asignaciones_confirmadas"])

        col5, col6, col7, col8 = st.columns(4)
        col5.metric("Aceptaciones", data["total_aceptaciones"])
        col6.metric("Rechazos", data["total_rechazos"])
        col7.metric("Sin Respuesta", data["total_sin_respuesta"])
        col8.metric("Tasa Aceptación", f"{data['tasa_aceptacion_global']:.1%}")

        st.markdown("---")

        # Detalle por comuna
        if data["comunas"]:
            st.subheader("Detalle por Comuna")

            df = pd.DataFrame(data["comunas"])
            df = df.rename(columns={
                "comuna": "Comuna",
                "volumen_paquetes": "Vol. Paquetes",
                "capacidad_oficial": "Cap. Oficial",
                "necesidad_apoyo": "Necesidad Apoyo",
                "backlog": "Backlog",
                "prioridad": "Prioridad",
                "contactados": "Contactados",
                "aceptados": "Aceptados",
                "rechazados": "Rechazados",
                "asignados": "Asignados",
            })

            # Tabla
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Gráficos
            col_g1, col_g2 = st.columns(2)

            with col_g1:
                fig = px.bar(
                    df,
                    x="Comuna",
                    y=["Vol. Paquetes", "Cap. Oficial", "Necesidad Apoyo"],
                    title="Volumen vs Capacidad por Comuna",
                    barmode="group",
                    color_discrete_sequence=["#636EFA", "#00CC96", "#EF553B"],
                )
                st.plotly_chart(fig, use_container_width=True)

            with col_g2:
                fig2 = px.bar(
                    df,
                    x="Comuna",
                    y=["Contactados", "Aceptados", "Rechazados", "Asignados"],
                    title="Estado de Contacto por Comuna",
                    barmode="group",
                    color_discrete_sequence=["#AB63FA", "#00CC96", "#EF553B", "#FFA15A"],
                )
                st.plotly_chart(fig2, use_container_width=True)

            # Mapa de calor de necesidad
            if len(df) > 1:
                fig3 = px.treemap(
                    df,
                    path=["Prioridad", "Comuna"],
                    values="Necesidad Apoyo",
                    title="Mapa de Calor - Necesidad de Apoyo por Comuna",
                    color="Necesidad Apoyo",
                    color_continuous_scale="RdYlGn_r",
                )
                st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("No hay datos de sobrecarga para esta fecha.")
    else:
        st.warning("No se pudo conectar al API. Asegúrate de que el servidor esté corriendo.")


# ==================== Performance ====================

elif page == "📊 Performance":
    st.title("Performance de Deliveries")

    perf = api_get("/dashboard/performance")
    if perf:
        df = pd.DataFrame(perf)
        if not df.empty:
            # KPIs
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Deliveries Activos", len(df))
            col2.metric("Tasa Aceptación Promedio", f"{df['tasa_aceptacion_calculada'].mean():.1%}")
            col3.metric("Total Asignaciones", int(df["total_asignaciones"].sum()))

            st.markdown("---")

            # Tabla de ranking
            st.subheader("Ranking de Deliveries")
            st.dataframe(
                df[["nombre", "comuna_residencia", "fidelizacion_score",
                    "total_contactos", "total_aceptaciones", "total_asignaciones",
                    "tasa_aceptacion_calculada"]].rename(columns={
                    "nombre": "Nombre",
                    "comuna_residencia": "Comuna",
                    "fidelizacion_score": "Fidelización",
                    "total_contactos": "Contactos",
                    "total_aceptaciones": "Aceptaciones",
                    "total_asignaciones": "Asignaciones",
                    "tasa_aceptacion_calculada": "Tasa Aceptación",
                }),
                use_container_width=True,
                hide_index=True,
            )

            # Gráfico de fidelización vs aceptación
            fig = px.scatter(
                df,
                x="fidelizacion_score",
                y="tasa_aceptacion_calculada",
                size="total_asignaciones",
                text="nombre",
                title="Fidelización vs Tasa de Aceptación",
                labels={
                    "fidelizacion_score": "Score Fidelización",
                    "tasa_aceptacion_calculada": "Tasa Aceptación",
                },
            )
            fig.update_traces(textposition="top center")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de performance.")


# ==================== Cargar Deliveries ====================

elif page == "📤 Cargar Deliveries":
    st.title("Cargar Deliveries (Excel/CSV)")

    st.markdown("""
    **Columnas esperadas:**
    - `delivery_id` (obligatorio) - Identificador único
    - `nombre` (obligatorio) - Nombre del repartidor
    - `telefono` (obligatorio) - Teléfono de contacto
    - `comuna_residencia` (obligatorio) - Comuna donde reside
    - `comunas_cobertura` - Comunas que puede cubrir
    - `vehiculo` - Tipo de vehículo
    - `capacidad_paquetes_dia` - Capacidad diaria
    - `fidelizacion_score` - Score de fidelización (0-1)
    - `disponibilidad_hoy` - Disponible hoy (si/no)
    - `estado` - activo/inactivo/bloqueado
    - `tasa_aceptacion` - Tasa histórica (0-1)
    """)

    uploaded = st.file_uploader("Seleccionar archivo", type=["xlsx", "xls", "csv"])

    if uploaded:
        if st.button("📤 Importar", type="primary"):
            with st.spinner("Importando..."):
                files = {"file": (uploaded.name, uploaded.getvalue(), uploaded.type)}
                result = api_post("/deliveries/import-excel", files=files)

            if result:
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Filas", result["total_filas"])
                col2.metric("Importados", result["importados"])
                col3.metric("Duplicados", result["duplicados"])
                col4.metric("Errores", result["errores"])

                if result.get("detalle_errores"):
                    st.warning("Errores encontrados:")
                    st.json(result["detalle_errores"])
                else:
                    st.success("Importación exitosa sin errores.")


# ==================== Cargar Demanda ====================

elif page == "📥 Cargar Demanda":
    st.title("Cargar Demanda por Comuna")

    tab1, tab2 = st.tabs(["📄 Formulario Manual", "📤 Desde Excel"])

    with tab1:
        st.markdown("### Agregar datos de demanda")
        with st.form("demand_form"):
            col1, col2 = st.columns(2)

            with col1:
                comuna = st.text_input("Comuna")
                volumen = st.number_input("Volumen de Paquetes", min_value=0, value=100)
                backlog = st.number_input("Backlog", min_value=0, value=0)

            with col2:
                fecha = st.date_input("Fecha", value=date.today())
                capacidad = st.number_input("Capacidad Delivery Oficial", min_value=0, value=50)
                prioridad = st.selectbox("Prioridad", ["baja", "media", "alta", "critica"])

            submitted = st.form_submit_button("Cargar Demanda", type="primary")

            if submitted and comuna:
                record = {
                    "fecha": str(fecha),
                    "comuna": comuna,
                    "volumen_paquetes": volumen,
                    "capacidad_delivery_oficial": capacidad,
                    "backlog": backlog,
                    "prioridad_operativa": prioridad,
                }
                result = api_post("/demand/load", json_data=[record])
                if result:
                    st.success(f"Demanda cargada: {result}")

    with tab2:
        st.markdown("### Cargar desde Excel/CSV")
        st.markdown("Columnas: `fecha`, `comuna`, `volumen_paquetes`, `capacidad_delivery_oficial`, `backlog`, `prioridad_operativa`")
        uploaded = st.file_uploader("Seleccionar archivo de demanda", type=["xlsx", "csv"], key="demand_upload")
        if uploaded and st.button("Cargar", key="load_demand_excel"):
            files = {"file": (uploaded.name, uploaded.getvalue(), uploaded.type)}
            result = api_post("/demand/load-excel", files=files)
            if result:
                st.success(f"Resultado: {json.dumps(result, indent=2)}")


# ==================== Ejecutar Matching ====================

elif page == "🔄 Ejecutar Matching":
    st.title("Ejecutar Motor de Matching")

    col1, col2 = st.columns(2)
    with col1:
        fecha_matching = st.date_input("Fecha", value=date.today(), key="match_fecha")
    with col2:
        comuna_match = st.text_input("Comuna (dejar vacío para todas)", key="match_comuna")

    if st.button("🔄 Ejecutar Matching", type="primary"):
        with st.spinner("Ejecutando matching..."):
            payload = {"fecha": str(fecha_matching)}
            if comuna_match:
                payload["comuna"] = comuna_match

            result = api_post("/matching/run", json_data=payload)

        if result:
            for r in result:
                st.subheader(f"📍 {r['comuna']}")
                st.markdown(
                    f"Necesidad: **{r['necesidad_apoyo']}** paquetes | "
                    f"Repartidores necesarios: **{r['repartidores_necesarios']}** | "
                    f"Candidatos elegibles: **{len(r['candidatos'])}**"
                )

                if r["candidatos"]:
                    df = pd.DataFrame(r["candidatos"])
                    st.dataframe(
                        df[["posicion_ranking", "nombre", "comuna_residencia", "score_total",
                            "score_proximidad", "score_disponibilidad", "score_fidelizacion"]].rename(columns={
                            "posicion_ranking": "#",
                            "nombre": "Nombre",
                            "comuna_residencia": "Comuna",
                            "score_total": "Score Total",
                            "score_proximidad": "Proximidad",
                            "score_disponibilidad": "Disponibilidad",
                            "score_fidelizacion": "Fidelización",
                        }),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.warning("No hay candidatos elegibles.")
                st.markdown("---")
        else:
            st.info("No se encontraron comunas sobrecargadas para la fecha seleccionada.")


# ==================== Contactar Deliveries ====================

elif page == "📞 Contactar Deliveries":
    st.title("Contactar Deliveries")

    col1, col2, col3 = st.columns(3)
    with col1:
        sr_id = st.number_input("ID Solicitud de Apoyo", min_value=1, value=1)
    with col2:
        canal = st.selectbox("Canal", ["whatsapp", "sms"])
    with col3:
        max_contactos = st.number_input("Máx contactos (0 = todos)", min_value=0, value=0)

    if st.button("📞 Enviar Contactos", type="primary"):
        with st.spinner("Enviando contactos..."):
            payload = {
                "support_request_id": sr_id,
                "canal": canal,
                "max_contactos": max_contactos if max_contactos > 0 else None,
            }
            result = api_post("/contact/send", json_data=payload)

        if result:
            col1, col2 = st.columns(2)
            col1.metric("Enviados", result["total_enviados"])
            col2.metric("Fallidos", result["total_fallidos"])

            if result.get("detalles"):
                st.subheader("Detalle de envíos")
                df = pd.DataFrame(result["detalles"])
                st.dataframe(df, use_container_width=True, hide_index=True)
