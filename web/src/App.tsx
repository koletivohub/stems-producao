import { useEffect, useState } from 'react'

type StemName = 'drums' | 'bass' | 'other' | 'vocals'

type StemScore = {
  si_sdr: number | null
  sub_error_db: number | null
  onset_corr: number | null
  utilidade: string
}

type ClipScore = {
  stems: Record<StemName, StemScore>
  bleed_corr: number
  tail_leak_db: number | null
  vocal_vazio_db: number | null
}

type Clip = {
  id: string
  label: string
  situation: string
  focus: string
  metrics: ClipScore
  audio: string
  figure: string
  start_seconds?: number
}

type ConfigRow = {
  id: string
  shifts: number
  overlap: number
  mean_si_sdr: number
  mean_sub_error_db: number
  mean_onset_corr: number
}

type Results = {
  model: string
  sample_rate: number
  criterios: {
    sub_error_db_max: number
    onset_corr_min: number
    margem_db: number
    utilidade: Record<string, string>
  }
  configs: ConfigRow[]
  winner: ConfigRow & { criterio: string; passou_limiar: boolean }
  clips: Clip[]
  en_den_dino: Clip
}

const STEMS: { id: StemName; label: string }[] = [
  { id: 'drums', label: 'Bateria' },
  { id: 'bass', label: 'Baixo' },
  { id: 'other', label: 'Outros' },
  { id: 'vocals', label: 'Voz' },
]

const USE: Record<string, string> = {
  utilizavel: 'Utilizável',
  utilizavel_com_edicao: 'Utilizável com edição',
  quebra: 'Quebra',
  nao_se_aplica: 'Não se aplica',
}

function fmt(value: number | null, suffix = '') {
  if (value === null || Number.isNaN(value)) return '—'
  return `${value.toFixed(2)}${suffix}`
}

function useTone(label: string) {
  if (label === 'utilizavel') return 'text-primary'
  if (label === 'utilizavel_com_edicao') return 'text-pink'
  if (label === 'quebra') return 'text-violet'
  return 'text-muted'
}

function formatDuration(seconds: number) {
  if (!Number.isFinite(seconds) || seconds <= 0) return ''
  const total = Math.round(seconds)
  const minutes = Math.floor(total / 60)
  const remain = total % 60
  return `${minutes}:${remain.toString().padStart(2, '0')}`
}

function Player({ src, label }: { src: string; label: string }) {
  const [duration, setDuration] = useState('')

  return (
    <label className="flex flex-col gap-1 text-xs text-muted">
      <span className="flex items-center justify-between gap-3">
        <span>{label}</span>
        <span>{duration || '…'}</span>
      </span>
      <audio
        controls
        preload="metadata"
        src={src}
        className="h-9 w-full"
        onLoadedMetadata={(event) => setDuration(formatDuration(event.currentTarget.duration))}
        onPlay={(event) => {
          const current = event.currentTarget
          document.querySelectorAll('audio').forEach((audio) => {
            if (audio !== current) audio.pause()
          })
        }}
      />
    </label>
  )
}

function MetricTable({ clip }: { clip: Clip }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[36rem] text-left text-sm">
        <thead className="text-xs uppercase tracking-wide text-muted">
          <tr>
            <th className="py-2 pr-3 font-medium">Stem</th>
            <th className="py-2 pr-3 font-medium">SI-SDR</th>
            <th className="py-2 pr-3 font-medium">Erro de sub</th>
            <th className="py-2 pr-3 font-medium">Onset</th>
            <th className="py-2 font-medium">Uso na mix</th>
          </tr>
        </thead>
        <tbody>
          {STEMS.map((stem) => {
            const row = clip.metrics.stems[stem.id]
            return (
              <tr key={stem.id} className="border-t border-border">
                <td className="py-2 pr-3">{stem.label}</td>
                <td className="py-2 pr-3">{fmt(row.si_sdr, ' dB')}</td>
                <td className="py-2 pr-3">{fmt(row.sub_error_db, ' dB')}</td>
                <td className="py-2 pr-3">{fmt(row.onset_corr)}</td>
                <td className={`py-2 ${useTone(row.utilidade)}`}>{USE[row.utilidade]}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function Listen({ clip }: { clip: Clip }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Player src={`/${clip.audio}/mix.wav`} label="Mix" />
      {STEMS.map((stem) => (
        <div key={stem.id} className="grid gap-2 rounded-xl border border-border bg-background p-3">
          <p className="font-display text-sm">{stem.label}</p>
          <Player src={`/${clip.audio}/ref_${stem.id}.wav`} label="Original" />
          <Player src={`/${clip.audio}/est_${stem.id}.wav`} label="Estimado" />
        </div>
      ))}
    </div>
  )
}

export function App() {
  const [data, setData] = useState<Results | null>(null)
  const [error, setError] = useState('')
  const [clipId, setClipId] = useState('')

  useEffect(() => {
    fetch('/results.json')
      .then((response) => {
        if (!response.ok) throw new Error('results.json ausente')
        return response.json()
      })
      .then((payload: Results) => {
        setData(payload)
        setClipId(payload.clips[0]?.id ?? '')
      })
      .catch(() => setError('Os resultados ainda não foram publicados neste build.'))
  }, [])

  const clip = data?.clips.find((item) => item.id === clipId) ?? data?.clips[0]

  return (
    <div className="min-h-dvh bg-background text-foreground">
      <header className="border-b border-border/70">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4 sm:px-8">
          <p className="font-display text-sm tracking-wide">Stems</p>
          <nav className="flex gap-4 text-sm text-muted">
            <a href="#grade" className="hover:text-foreground">Grade</a>
            <a href="#clipes" className="hover:text-foreground">Clipes</a>
            <a href="#dino" className="hover:text-foreground">En Den Dino</a>
            <a href="#guia" className="hover:text-foreground">Guia</a>
          </nav>
        </div>
      </header>

      <main className="mx-auto flex max-w-6xl flex-col gap-14 px-5 py-12 sm:px-8">
        <section className="max-w-3xl">
          <p className="text-sm text-primary">Arthur Moura Barbosa · Produção Musical</p>
          <h1 className="mt-3 font-display text-4xl leading-tight sm:text-5xl">
            Limites da separação automática de stems
          </h1>
          <p className="mt-4 text-lg text-muted">
            Protocolo com o modelo aberto HT Demucs sobre seis clipes controlados e um trecho de 20 segundos de En Den Dino. A utilidade na mix segue limiares de SI-SDR, sem banca de escuta.
          </p>
        </section>

        {error && <p className="text-pink">{error}</p>}

        {data && (
          <>
            <section className="grid gap-4 md:grid-cols-3">
              <article className="rounded-2xl border border-border bg-elevated p-5">
                <p className="text-xs uppercase tracking-wide text-muted">Configuração</p>
                <p className="mt-2 font-display text-2xl">
                  shifts {data.winner.shifts} · overlap {data.winner.overlap}
                </p>
                <p className="mt-2 text-sm text-muted">{data.winner.criterio.replaceAll('_', ' ')}</p>
              </article>
              <article className="rounded-2xl border border-border bg-elevated p-5">
                <p className="text-xs uppercase tracking-wide text-muted">SI-SDR médio</p>
                <p className="mt-2 font-display text-2xl text-primary">{fmt(data.winner.mean_si_sdr, ' dB')}</p>
              </article>
              <article className="rounded-2xl border border-border bg-elevated p-5">
                <p className="text-xs uppercase tracking-wide text-muted">Sub e onset</p>
                <p className="mt-2 font-display text-2xl">
                  {fmt(data.winner.mean_sub_error_db, ' dB')}
                </p>
                <p className="mt-1 text-sm text-muted">onset {fmt(data.winner.mean_onset_corr)}</p>
              </article>
            </section>

            <section id="grade">
              <h2 className="font-display text-2xl">Grade</h2>
              <p className="mt-2 max-w-3xl text-muted">
                Quatro configurações de {data.model}. Entra quem fica com erro de sub até {data.criterios.sub_error_db_max} dB e correlação de onset a partir de {data.criterios.onset_corr_min}. Se a segunda melhor fica a menos de {data.criterios.margem_db} dB, vale a mais leve.
              </p>
              <div className="mt-4 overflow-x-auto rounded-2xl border border-border">
                <table className="w-full min-w-[32rem] text-left text-sm">
                  <thead className="bg-card text-xs uppercase tracking-wide text-muted">
                    <tr>
                      <th className="px-4 py-3 font-medium">Shifts</th>
                      <th className="px-4 py-3 font-medium">Overlap</th>
                      <th className="px-4 py-3 font-medium">SI-SDR</th>
                      <th className="px-4 py-3 font-medium">Sub</th>
                      <th className="px-4 py-3 font-medium">Onset</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.configs.map((row) => {
                      const selected = row.shifts === data.winner.shifts && row.overlap === data.winner.overlap
                      return (
                        <tr key={row.id} className={selected ? 'bg-primary/10' : 'border-t border-border'}>
                          <td className="px-4 py-3">{row.shifts}</td>
                          <td className="px-4 py-3">{row.overlap}</td>
                          <td className="px-4 py-3">{fmt(row.mean_si_sdr, ' dB')}</td>
                          <td className="px-4 py-3">{fmt(row.mean_sub_error_db, ' dB')}</td>
                          <td className="px-4 py-3">{fmt(row.mean_onset_corr)}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </section>

            <section id="clipes" className="flex flex-col gap-5">
              <h2 className="font-display text-2xl">Clipes controlados</h2>
              <div className="flex flex-wrap gap-2">
                {data.clips.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setClipId(item.id)}
                    className={`rounded-full px-4 py-2 text-sm ${
                      item.id === clip?.id ? 'bg-primary text-white' : 'bg-card text-muted'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
              {clip && (
                <article className="flex flex-col gap-5 rounded-2xl border border-border bg-elevated p-5">
                  <div>
                    <h3 className="font-display text-xl">{clip.label}</h3>
                    <p className="mt-2 text-muted">{clip.focus}</p>
                  </div>
                  <MetricTable clip={clip} />
                  <p className="text-sm text-muted">
                    Correlação entre stems estimados: {fmt(clip.metrics.bleed_corr)}. Vazamento de cauda: {fmt(clip.metrics.tail_leak_db, ' dB')}. Vocal inventado: {fmt(clip.metrics.vocal_vazio_db, ' dB')}.
                  </p>
                  <img src={`/${clip.figure}`} alt={`Espectrogramas de ${clip.label}`} className="w-full rounded-xl border border-border" />
                  <Listen clip={clip} />
                </article>
              )}
            </section>

            <section id="dino" className="flex flex-col gap-5">
              <h2 className="font-display text-2xl">En Den Dino</h2>
              <article className="flex flex-col gap-5 rounded-2xl border border-border bg-elevated p-5">
                <p className="text-muted">{data.en_den_dino.focus}</p>
                <p className="text-sm text-muted">Início do trecho: {fmt(data.en_den_dino.start_seconds ?? null, ' s')}.</p>
                <MetricTable clip={data.en_den_dino} />
                <img src={`/${data.en_den_dino.figure}`} alt="Espectrogramas de En Den Dino" className="w-full rounded-xl border border-border" />
                <Listen clip={data.en_den_dino} />
              </article>
            </section>

            <section id="guia" className="max-w-3xl">
              <h2 className="font-display text-2xl">Guia de uso</h2>
              <ul className="mt-4 flex flex-col gap-3 text-muted">
                <li>SI-SDR de 8 dB ou mais: o stem estimado aguenta seguir na mix com correção leve.</li>
                <li>De 4 dB a menos de 8 dB: serve como ponto de partida e pede edição.</li>
                <li>Abaixo de 4 dB: a separação quebra para uso direto naquele stem.</li>
                <li>Cauda com valor positivo alto indica reverberação vazando para os outros stems.</li>
                <li>En Den Dino não tem vocal. O SI-SDR de voz não se aplica; o nível do vocal estimado mede o que o modelo inventa.</li>
              </ul>
            </section>
          </>
        )}
      </main>
    </div>
  )
}
