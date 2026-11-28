import { PlannedComponents } from './components/PlannedComponents'
import './App.css'

function App() {
  return (
    <div className="app-shell">
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <header className="site-header">
        <span className="wordmark">BTCUSDT <span>/ AI Trading Agent</span></span>
        <span className="badge">Paper Trading</span>
      </header>

      <main id="contenido">
        <section className="intro" aria-labelledby="titulo">
          <p className="eyebrow">Proyecto académico · Deep Learning para Finanzas</p>
          <h1 id="titulo">BTCUSDT AI<br /><span>Trading Agent</span></h1>
          <p className="lead">Observar el mercado. Evaluar con inteligencia local.
            Simular con riesgo controlado.</p>
          <dl className="market-details">
            <div><dt>Mercado previsto</dt><dd>BTCUSDT / MEXC Spot</dd></div>
            <div><dt>Frecuencia prevista</dt><dd>Diaria · UTC</dd></div>
            <div><dt>Modalidad</dt><dd>Solo dinero virtual</dd></div>
          </dl>
        </section>

        <section className="development-panel" aria-labelledby="estado">
          <div>
            <p className="eyebrow">Estado de desarrollo</p>
            <h2 id="estado">La base está tomando forma.</h2>
            <p>Interfaz inicial. El backend aún no está integrado.</p>
          </div>
          <p className="development-note">Los datos de mercado, los pronósticos y la
            simulación estarán disponibles en etapas posteriores autorizadas.</p>
        </section>

        <PlannedComponents />
      </main>

      <footer className="site-footer">
        <p>Uso académico y experimental. Exclusivamente Paper Trading.</p>
        <p>Sin fondos reales · Sin apalancamiento · Sin posiciones cortas</p>
      </footer>
    </div>
  )
}

export default App