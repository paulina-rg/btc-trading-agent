const components = [
  { name: 'Observación del mercado', category: 'MEXC Spot',
    description: 'Obtención y validación de velas diarias cerradas de BTCUSDT mediante el backend.' },
  { name: 'Pronóstico LSTM', category: 'Deep Learning',
    description: 'Inferencia con el modelo y los escaladores congelados, tras verificar sus artefactos.' },
  { name: 'Propuesta del agente', category: 'LLM local',
    description: 'Consulta a Ollama mediante un gateway privado. El LLM propone y justifica acciones.' },
  { name: 'Riesgo y simulación', category: 'Paper Trading',
    description: 'El riesgo determina la cantidad y autoriza. El simulador ejecuta solo con dinero virtual.' },
]

export function PlannedComponents() {
  return (
    <section className="planned-section" aria-labelledby="componentes">
      <div className="section-heading">
        <h2 id="componentes">Componentes previstos</h2>
        <p>Pendientes de implementación e integración</p>
      </div>
      <ul className="component-grid">
        {components.map((component) => (
          <li className="component-card" key={component.name}>
            <p className="eyebrow">{component.category}</p>
            <h3>{component.name}</h3>
            <p>{component.description}</p>
          </li>
        ))}
      </ul>
    </section>
  )
}