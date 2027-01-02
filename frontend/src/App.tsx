import { useEffect, useMemo, useRef, useState, type CSSProperties, type ChangeEvent, type DragEvent, type KeyboardEvent } from 'react'
import {
  Activity, AlertCircle, ArrowRight, BarChart3, BookOpen, Check, CheckCircle2, ChevronDown, ChevronLeft,
  CircleHelp, Clock3, FileText, Filter, Flag, Lightbulb, Mail, Menu, MoreHorizontal,
  PanelLeftOpen, Plus, RefreshCw, RotateCcw, Rocket, Search, Settings2, ShieldCheck, Sparkles, Target, Timer, Trash2, Trophy, Upload, UserRound, UsersRound, X, XCircle,
} from 'lucide-react'

type SubjectId = 'algo' | 'database' | 'distributed'
type Difficulty = 'Facile' | 'Intermédiaire' | 'Difficile'
type Document = { id: string; name: string; pages: number; subject: SubjectId; notionCount: number }
type Subject = { id: SubjectId; label: string; short: string; documents: Document[] }
type View = 'generate' | 'quiz' | 'results' | 'admin'
type QuizQuestion = { id: string; number: number; prompt: string; options: string[]; correctIndex: number; notion: string; explanation: string }
type QuizAnswers = Record<string, number | undefined>

const demoQuestions: QuizQuestion[] = [
  { id: 'merge-complexity', number: 1, prompt: 'Quelle est la complexité temporelle du tri fusion, dans le pire des cas ?', options: ['O(n)', 'O(n log n)', 'O(log n)', 'O(n²)'], correctIndex: 1, notion: 'Tri fusion', explanation: 'Le tri fusion divise le tableau en deux puis fusionne les sous-tableaux à chaque niveau, soit O(n log n).' },
  { id: 'binary-search', number: 2, prompt: 'Dans un tableau trié, quelle est la complexité d’une recherche dichotomique ?', options: ['O(n²)', 'O(n)', 'O(log n)', 'O(1)'], correctIndex: 2, notion: 'Notation grand O', explanation: 'Chaque étape divise l’espace de recherche par deux : la recherche dichotomique s’exécute en O(log n).' },
  { id: 'array-traversal', number: 3, prompt: 'Quel est le coût d’un parcours complet d’un tableau de n éléments ?', options: ['O(log n)', 'O(n log n)', 'O(1)', 'O(n)'], correctIndex: 3, notion: 'Notation grand O', explanation: 'Un parcours visite chaque élément une fois, le coût augmente donc linéairement avec n.' },
]

const MAX_PDF_SIZE = 15 * 1024 * 1024

function formatFileSize(bytes: number) {
  return `${(bytes / (1024 * 1024)).toFixed(bytes >= 1024 * 1024 ? 1 : 2)} Mio`
}

const demoSubjects: Subject[] = [
  { id: 'algo', label: 'Algorithmique', short: 'AL', documents: [
    { id: 'tris', name: 'Complexité et tris.pdf', pages: 24, subject: 'algo', notionCount: 6 },
    { id: 'graphes', name: 'Graphes — parcours et algorithmes.pdf', pages: 31, subject: 'algo', notionCount: 8 },
  ] },
  { id: 'database', label: 'Bases de données', short: 'BD', documents: [
    { id: 'sql', name: 'Cours_SQL.pdf', pages: 42, subject: 'database', notionCount: 9 },
    { id: 'modelisation', name: 'Modélisation relationnelle.pdf', pages: 27, subject: 'database', notionCount: 5 },
  ] },
  { id: 'distributed', label: 'Systèmes distribués', short: 'SD', documents: [
    { id: 'consensus', name: 'Consensus et tolérance aux pannes.pdf', pages: 19, subject: 'distributed', notionCount: 5 },
  ] },
]

const notionsBySubject: Record<SubjectId, string[]> = {
  algo: ['Notation grand O', 'Tri fusion', 'Tri rapide', 'Récursivité', 'Graphes'],
  database: ['Jointures SQL', 'GROUP BY et agrégats', 'Normalisation', 'Clés primaires'],
  distributed: ['Consensus', 'Élection', 'Réplication', 'Tolérance aux pannes'],
}

const navItems = [
  { label: 'Générer un quiz', icon: Sparkles, destination: 'generate' },
  { label: 'Passer un quiz', icon: Target, destination: 'quiz' },
  { label: 'Résultats et corrections', icon: Trophy, destination: 'results' },
  { label: 'Administration', icon: Settings2, destination: 'admin' },
]

type AdminSection = 'stats' | 'users' | 'reports'
type UserStatus = 'Actif' | 'Désactivé'
type ReportStatus = 'En attente' | 'En cours' | 'Résolu'
type AdminUser = { id: string; name: string; email: string; role: 'Étudiant' | 'Administrateur'; registered: string; status: UserStatus; initials: string }
type AdminReport = { id: string; title: string; author: string; date: string; context: string; status: ReportStatus; detail: string }
type PendingAdminAction = { kind: 'user'; id: string; nextStatus: UserStatus } | { kind: 'report'; id: string; nextStatus: ReportStatus }

const demoUsers: AdminUser[] = [
  { id: 'camille', name: 'Camille Martin', email: 'camille.martin@demo.studynova.fr', role: 'Étudiant', registered: '12 sept. 2026', status: 'Actif', initials: 'CM' },
  { id: 'nora', name: 'Nora Benali', email: 'nora.benali@demo.studynova.fr', role: 'Étudiant', registered: '18 sept. 2026', status: 'Actif', initials: 'NB' },
  { id: 'lucas', name: 'Lucas Perrin', email: 'lucas.perrin@demo.studynova.fr', role: 'Étudiant', registered: '02 oct. 2026', status: 'Désactivé', initials: 'LP' },
  { id: 'admin-demo', name: 'Alex Renaud', email: 'admin@demo.studynova.fr', role: 'Administrateur', registered: '01 sept. 2026', status: 'Actif', initials: 'AR' },
]

const demoReports: AdminReport[] = [
  { id: 'report-1', title: 'Réponse correcte signalée comme fausse', author: 'Camille Martin', date: 'Aujourd’hui, 09:42', context: 'Algorithmique · Complexité et tris.pdf', status: 'En attente', detail: 'La question sur la complexité du tri fusion semble présenter une correction incohérente selon le document source.' },
  { id: 'report-2', title: 'Question trop ambiguë', author: 'Nora Benali', date: 'Hier, 16:18', context: 'Bases de données · Cours_SQL.pdf', status: 'En cours', detail: 'Les choix de réponse se recouvrent partiellement pour la question sur les jointures externes.' },
  { id: 'report-3', title: 'Document source manquant', author: 'Lucas Perrin', date: '24 nov. 2026', context: 'Systèmes distribués · Consensus.pdf', status: 'Résolu', detail: 'Le document associé à la question a été retiré de la bibliothèque de démonstration.' },
  { id: 'report-4', title: 'Explication à préciser', author: 'Camille Martin', date: '21 nov. 2026', context: 'Algorithmique · Graphes.pdf', status: 'En attente', detail: 'L’explication donnée après la réponse ne cite pas encore la notion concernée.' },
]

function AdminConfirmDialog({ title, description, confirmLabel, onCancel, onConfirm }: { title: string; description: string; confirmLabel: string; onCancel: () => void; onConfirm: () => void }) {
  const confirmRef = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    confirmRef.current?.focus()
    const handleKeyDown = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') onCancel() }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onCancel])
  return <div className="admin-modal-backdrop"><div className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="admin-confirm-title"><div className="admin-modal-icon"><ShieldCheck size={20} /></div><h2 id="admin-confirm-title">{title}</h2><p>{description}</p><div className="admin-modal-actions"><button type="button" className="admin-secondary-button" onClick={onCancel}>Annuler</button><button type="button" className="admin-danger-button" ref={confirmRef} onClick={onConfirm}>{confirmLabel}</button></div></div></div>
}

function AdminWorkspace() {
  const [section, setSection] = useState<AdminSection>('stats')
  const [users, setUsers] = useState<AdminUser[]>(demoUsers)
  const [reports, setReports] = useState<AdminReport[]>(demoReports)
  const [search, setSearch] = useState('')
  const [userFilter, setUserFilter] = useState<'Tous' | UserStatus>('Tous')
  const [reportFilter, setReportFilter] = useState<'Tous' | ReportStatus>('Tous')
  const [selectedUser, setSelectedUser] = useState<AdminUser | null>(null)
  const [selectedReport, setSelectedReport] = useState<AdminReport | null>(null)
  const [pendingAction, setPendingAction] = useState<PendingAdminAction | null>(null)
  const [toast, setToast] = useState<string | null>(null)

  const filteredUsers = useMemo(() => users.filter((user) => {
    const query = search.trim().toLowerCase()
    const matchesSearch = !query || user.name.toLowerCase().includes(query) || user.email.toLowerCase().includes(query)
    return matchesSearch && (userFilter === 'Tous' || user.status === userFilter)
  }), [users, search, userFilter])
  const filteredReports = useMemo(() => reports.filter((report) => reportFilter === 'Tous' || report.status === reportFilter), [reports, reportFilter])
  const activeUsers = users.filter((user) => user.status === 'Actif').length
  const pendingReports = reports.filter((report) => report.status !== 'Résolu').length

  function applyPendingAction() {
    if (!pendingAction) return
    if (pendingAction.kind === 'user') {
      setUsers((current) => current.map((user) => user.id === pendingAction.id ? { ...user, status: pendingAction.nextStatus } : user))
      setSelectedUser(null)
      setToast(`Utilisateur ${pendingAction.nextStatus === 'Actif' ? 'activé' : 'désactivé'} dans la démo.`)
    } else {
      setReports((current) => current.map((report) => report.id === pendingAction.id ? { ...report, status: pendingAction.nextStatus } : report))
      setSelectedReport(null)
      setToast(`Signalement marqué « ${pendingAction.nextStatus} » dans la démo.`)
    }
    setPendingAction(null)
  }

  function statusClass(status: string) { return status.toLowerCase().replace(/\s+/g, '-') }

  const sectionTitle = section === 'stats' ? 'Statistiques' : section === 'users' ? 'Gestion des utilisateurs' : 'Gestion des signalements'
  const sectionDescription = section === 'stats' ? 'Une vue d’ensemble de l’activité de la plateforme.' : section === 'users' ? 'Consultez et modifiez les comptes de démonstration.' : 'Suivez les retours envoyés sur les questions.'

  return <div className="admin-view">
    <section className="admin-header"><div><div className="eyebrow"><span className="eyebrow-line" /> ADMINISTRATION</div><h1>{sectionTitle}<span className="heading-dot">.</span></h1><p>{sectionDescription}</p></div><div className="admin-demo-banner"><ShieldCheck size={18} /><div><strong>Accès administrateur de démonstration</strong><span>Les rôles student/admin seront contrôlés par FastAPI dans la version connectée.</span></div></div></section>
    <div className="admin-layout">
      <aside className="admin-subnav" aria-label="Navigation administration"><div className="admin-subnav-label">ESPACE ADMIN</div><button type="button" className={section === 'stats' ? 'active' : ''} onClick={() => setSection('stats')}><BarChart3 size={17} /> Statistiques</button><button type="button" className={section === 'users' ? 'active' : ''} onClick={() => setSection('users')}><UsersRound size={17} /> Utilisateurs<span>{users.length}</span></button><button type="button" className={section === 'reports' ? 'active' : ''} onClick={() => setSection('reports')}><Flag size={17} /> Signalements{pendingReports > 0 && <span className="admin-alert-count">{pendingReports}</span>}</button><div className="admin-subnav-footer"><ShieldCheck size={15} /><span>Accès admin<br /><strong>Mode démonstration</strong></span></div></aside>
      <div className="admin-content">
        {section === 'stats' && <>
          <div className="admin-section-heading"><div><h2>Vue d’ensemble</h2><p>Données fictives, mises à jour localement pour la démonstration.</p></div><span className="admin-date"><Clock3 size={14} /> 7 derniers jours</span></div>
          <div className="admin-kpis"><div className="admin-kpi"><span className="kpi-icon purple"><UsersRound size={18} /></span><div><strong>4</strong><span>Utilisateurs inscrits</span></div><small>+1 ce mois</small></div><div className="admin-kpi"><span className="kpi-icon green"><Activity size={18} /></span><div><strong>{activeUsers}</strong><span>Utilisateurs actifs</span></div><small className="positive">75% du total</small></div><div className="admin-kpi"><span className="kpi-icon amber"><CheckCircle2 size={18} /></span><div><strong>36</strong><span>Quiz terminés</span></div><small>+12 cette semaine</small></div><div className="admin-kpi"><span className="kpi-icon lavender"><FileText size={18} /></span><div><strong>12</strong><span>Documents importés</span></div><small>Démo locale</small></div></div>
          <div className="admin-chart-grid"><section className="admin-panel activity-panel"><div className="panel-heading"><div><h3>Activité de la plateforme</h3><p>Sessions et quiz terminés sur les derniers jours</p></div><span className="chart-legend"><i /> Sessions</span></div><div className="activity-chart"><div className="chart-y-labels"><span>12</span><span>8</span><span>4</span><span>0</span></div><svg viewBox="0 0 640 205" role="img" aria-label="Courbe d’activité des sept derniers jours"><line x1="32" y1="20" x2="620" y2="20" /><line x1="32" y1="75" x2="620" y2="75" /><line x1="32" y1="130" x2="620" y2="130" /><line x1="32" y1="185" x2="620" y2="185" /><path className="chart-area" d="M32 153 C80 132, 105 145, 130 111 S180 125, 214 95 S270 113, 300 78 S350 99, 386 62 S440 96, 473 72 S520 91, 556 48 S594 67, 620 38 L620 185 L32 185 Z" /><path className="chart-line" d="M32 153 C80 132, 105 145, 130 111 S180 125, 214 95 S270 113, 300 78 S350 99, 386 62 S440 96, 473 72 S520 91, 556 48 S594 67, 620 38" /><circle cx="620" cy="38" r="5" /><circle cx="386" cy="62" r="4" /></svg><div className="chart-x-labels"><span>Lun 21</span><span>Mar 22</span><span>Mer 23</span><span>Jeu 24</span><span>Ven 25</span><span>Sam 26</span><span>Dim 27</span></div></div></section><section className="admin-panel subject-panel"><div className="panel-heading"><div><h3>Quiz par matière</h3><p>Répartition des sessions terminées</p></div><BarChart3 size={17} /></div><div className="subject-bars"><div><span><b>Algorithmique</b><em>18</em></span><i><strong style={{ width: '78%' }} /></i></div><div><span><b>Bases de données</b><em>11</em></span><i><strong style={{ width: '54%' }} /></i></div><div><span><b>Systèmes distribués</b><em>7</em></span><i><strong style={{ width: '34%' }} /></i></div></div><button type="button" className="panel-link" onClick={() => setSection('reports')}>Voir les signalements <ArrowRight size={14} /></button></section></div>
          <section className="admin-panel admin-report-summary"><div className="panel-heading"><div><h3>Signalements à traiter</h3><p>Les retours récents nécessitant une attention.</p></div><span className="summary-badge">{pendingReports} en cours</span></div><div className="summary-report-row"><span className="report-summary-icon"><Flag size={15} /></span><div><strong>{reports.find((report) => report.status === 'En attente')?.title ?? 'Aucun signalement en attente'}</strong><span>Dernier retour · {reports.find((report) => report.status === 'En attente')?.date ?? '—'}</span></div><button type="button" onClick={() => setSection('reports')}>Ouvrir <ArrowRight size={14} /></button></div></section>
        </>}
        {section === 'users' && <section className="admin-panel admin-list-panel"><div className="admin-section-heading list-heading"><div><h2>Utilisateurs</h2><p>4 comptes fictifs pour tester les actions d’administration.</p></div><span className="admin-demo-chip">Données de démonstration</span></div><div className="admin-toolbar"><label className="admin-search"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Rechercher un nom ou un email" aria-label="Rechercher un utilisateur" /></label><div className="filter-group" role="group" aria-label="Filtrer les utilisateurs">{(['Tous', 'Actif', 'Désactivé'] as const).map((filter) => <button type="button" key={filter} className={userFilter === filter ? 'active' : ''} onClick={() => setUserFilter(filter)}>{filter}</button>)}</div></div>{filteredUsers.length === 0 ? <div className="admin-empty"><Search size={22} /><strong>Aucun utilisateur trouvé</strong><p>Modifiez votre recherche ou le filtre de statut.</p></div> : <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Utilisateur</th><th>Rôle</th><th>Inscription</th><th>Statut</th><th>Action</th></tr></thead><tbody>{filteredUsers.map((user) => <tr key={user.id} onClick={() => setSelectedUser(user)} tabIndex={0} onKeyDown={(event) => { if (event.key === 'Enter') setSelectedUser(user) }}><td><div className="table-user"><span className="table-avatar">{user.initials}</span><span><strong>{user.name}</strong><small>{user.email}</small></span></div></td><td><span className={`role-pill ${user.role === 'Administrateur' ? 'admin-role' : ''}`}>{user.role}</span></td><td>{user.registered}</td><td><span className={`status-pill ${statusClass(user.status)}`}><i />{user.status}</span></td><td><button type="button" className="table-action" onClick={(event) => { event.stopPropagation(); if (user.role === 'Administrateur') setToast('Le compte administrateur ne peut pas être modifié dans la démo.'); else setPendingAction({ kind: 'user', id: user.id, nextStatus: user.status === 'Actif' ? 'Désactivé' : 'Actif' }) }}>{user.role === 'Administrateur' ? 'Protégé' : user.status === 'Actif' ? 'Désactiver' : 'Activer'}</button></td></tr>)}</tbody></table></div>}</section>}
        {section === 'reports' && <section className="admin-panel admin-list-panel"><div className="admin-section-heading list-heading"><div><h2>Signalements</h2><p>Les signalements sont fictifs et modifiables localement uniquement.</p></div><span className="admin-demo-chip">{reports.length} signalements</span></div><div className="filter-group report-filters" role="group" aria-label="Filtrer les signalements">{(['Tous', 'En attente', 'En cours', 'Résolu'] as const).map((filter) => <button type="button" key={filter} className={reportFilter === filter ? 'active' : ''} onClick={() => setReportFilter(filter)}>{filter}</button>)}</div>{filteredReports.length === 0 ? <div className="admin-empty"><Flag size={22} /><strong>Aucun signalement dans ce statut</strong><p>Essayez un autre filtre pour afficher les retours de démonstration.</p></div> : <div className="report-list">{filteredReports.map((report) => <button type="button" className="report-row" key={report.id} onClick={() => setSelectedReport(report)}><span className={`report-status-mark ${statusClass(report.status)}`}><Flag size={16} /></span><span className="report-row-copy"><strong>{report.title}</strong><small>{report.author} · {report.date}</small><em>{report.context}</em></span><span className={`status-pill ${statusClass(report.status)}`}><i />{report.status}</span><ChevronDown className="report-chevron" size={17} /></button>)}</div>}</section>}
      </div>
    </div>
    <footer className="admin-footer"><ShieldCheck size={15} /><span><strong>Accès administrateur</strong> · Mode démonstration, aucune donnée réelle n’est exposée.</span><span>FastAPI contrôlera les rôles dans la version connectée.</span></footer>
    {selectedUser && <div className="admin-modal-backdrop" onClick={() => setSelectedUser(null)}><div className="admin-modal detail-modal" role="dialog" aria-modal="true" aria-labelledby="user-detail-title" onClick={(event) => event.stopPropagation()}><button type="button" className="detail-close" onClick={() => setSelectedUser(null)} aria-label="Fermer"><X size={17} /></button><div className="detail-avatar">{selectedUser.initials}</div><h2 id="user-detail-title">{selectedUser.name}</h2><p className="detail-subtitle">{selectedUser.role} · Compte de démonstration</p><div className="detail-fields"><div><span>Email</span><strong>{selectedUser.email}</strong></div><div><span>Inscription</span><strong>{selectedUser.registered}</strong></div><div><span>Statut</span><strong className={`status-pill ${statusClass(selectedUser.status)}`}><i />{selectedUser.status}</strong></div></div>{selectedUser.role === 'Administrateur' ? <p className="detail-note"><ShieldCheck size={14} /> Le compte administrateur est protégé dans cette démo.</p> : <button type="button" className="admin-danger-button detail-action" onClick={() => { setSelectedUser(null); setPendingAction({ kind: 'user', id: selectedUser.id, nextStatus: selectedUser.status === 'Actif' ? 'Désactivé' : 'Actif' }) }}>{selectedUser.status === 'Actif' ? 'Désactiver le compte' : 'Activer le compte'}</button>}</div></div>}
    {selectedReport && <div className="admin-modal-backdrop" onClick={() => setSelectedReport(null)}><div className="admin-modal detail-modal report-detail-modal" role="dialog" aria-modal="true" aria-labelledby="report-detail-title" onClick={(event) => event.stopPropagation()}><button type="button" className="detail-close" onClick={() => setSelectedReport(null)} aria-label="Fermer"><X size={17} /></button><div className="detail-report-icon"><Flag size={20} /></div><span className={`status-pill ${statusClass(selectedReport.status)}`}><i />{selectedReport.status}</span><h2 id="report-detail-title">{selectedReport.title}</h2><p className="detail-subtitle">{selectedReport.author} · {selectedReport.date}</p><div className="report-context"><span>Contexte</span><strong>{selectedReport.context}</strong></div><p className="report-detail-copy">{selectedReport.detail}</p><div className="report-status-actions"><span>Changer le statut</span>{(['En attente', 'En cours', 'Résolu'] as ReportStatus[]).map((status) => <button type="button" key={status} className={selectedReport.status === status ? 'active' : ''} onClick={() => selectedReport.status !== status && (setSelectedReport(null), setPendingAction({ kind: 'report', id: selectedReport.id, nextStatus: status }))}>{status}</button>)}</div></div></div>}
    {pendingAction && <AdminConfirmDialog title={pendingAction.kind === 'user' ? 'Confirmer le changement de compte' : 'Confirmer le changement de statut'} description={pendingAction.kind === 'user' ? `Cette action modifiera le statut de ${users.find((user) => user.id === pendingAction.id)?.name ?? 'cet utilisateur'} dans les données locales de démonstration.` : `Ce signalement sera marqué « ${pendingAction.nextStatus} » dans les données locales de démonstration.`} confirmLabel="Confirmer" onCancel={() => setPendingAction(null)} onConfirm={applyPendingAction} />}
    {toast && <div className="admin-toast" role="status" aria-live="polite"><CheckCircle2 size={16} /><span>{toast}</span><button type="button" onClick={() => setToast(null)} aria-label="Fermer la notification"><X size={14} /></button></div>}
  </div>
}

type QuizPageProps = {
  question: QuizQuestion
  questionIndex: number
  answers: QuizAnswers
  onAnswer: (index: number) => void
  onPrevious: () => void
  onNext: () => void
  onFinish: () => void
  onExit: () => void
}

function QuizPage({ question, questionIndex, answers, onAnswer, onPrevious, onNext, onFinish, onExit }: QuizPageProps) {
  const selected = answers[question.id]
  const isLast = questionIndex === demoQuestions.length - 1
  const progress = ((questionIndex + 1) / demoQuestions.length) * 100
  const answerRefs = useRef<Array<HTMLButtonElement | null>>([])

  function handleAnswerKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (!['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'].includes(event.key)) return
    event.preventDefault()
    const direction = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : -1
    const nextIndex = (index + direction + question.options.length) % question.options.length
    onAnswer(nextIndex)
    requestAnimationFrame(() => answerRefs.current[nextIndex]?.focus())
  }

  return (
    <div className="quiz-view">
      <section className="quiz-topline"><div><div className="eyebrow"><span className="eyebrow-line" /> SESSION EN COURS</div><h1>Passer un quiz<span className="heading-dot">.</span></h1><p>Algorithmique <span>·</span> Complexité et tris.pdf</p></div><div className="demo-label"><span className="demo-dot" /> Quiz de démonstration</div></section>
      <section className="quiz-context"><div className="quiz-context-icon"><FileText size={17} /></div><div><strong>Algorithmique</strong><span>Complexité et tris.pdf · 24 pages</span></div><div className="context-divider" /><div className="quiz-context-stat"><span>3 questions</span><small>Configuration démo</small></div><button className="leave-quiz" type="button" onClick={onExit}>Quitter la session <X size={15} /></button></section>
      <section className="quiz-progress-card"><div className="progress-header"><strong>Question {questionIndex + 1} <span>sur {demoQuestions.length}</span></strong><span>{Math.round(progress)}% complété</span></div><div className="progress-track"><div className="progress-value" style={{ width: `${progress}%` }} /></div><div className="question-dots" aria-label="Progression des questions">{demoQuestions.map((item, index) => <span key={item.id} className={`${index < questionIndex ? 'done' : ''} ${index === questionIndex ? 'current' : ''}`} />)}</div></section>
      <section className="question-layout">
        <article className="question-card"><div className="question-label"><span>QUESTION {String(question.number).padStart(2, '0')}</span><span className="notion-label"><Target size={13} /> {question.notion}</span></div><h2>{question.prompt}</h2><p className="answer-instruction">Sélectionnez une seule réponse.</p><div className="answers" role="radiogroup" aria-label="Choix de réponse">{question.options.map((option, index) => <button key={option} ref={(element) => { answerRefs.current[index] = element }} type="button" className={`answer-card ${selected === index ? 'selected' : ''}`} role="radio" aria-checked={selected === index} tabIndex={selected === index || (selected === undefined && index === 0) ? 0 : -1} onClick={() => onAnswer(index)} onKeyDown={(event) => handleAnswerKeyDown(event, index)}><span className="answer-letter">{String.fromCharCode(65 + index)}</span><span>{option}</span>{selected === index && <CheckCircle2 className="answer-check" size={19} />}</button>)}</div><div className="question-actions"><button className="secondary-action" type="button" onClick={onPrevious} disabled={questionIndex === 0}><ChevronLeft size={17} /> Précédent</button><button className="next-action" type="button" onClick={isLast ? onFinish : onNext} disabled={selected === undefined}>{isLast ? <>Terminer le quiz <Flag size={16} /></> : <>Question suivante <ArrowRight size={17} /></>}</button></div>{selected === undefined && <p className="answer-hint" role="status"><CircleHelp size={14} /> Choisissez une réponse pour continuer</p>}</article>
        <aside className="quiz-side-note"><div className="side-note-icon"><Sparkles size={18} /></div><h3>Restez concentrée</h3><p>Une question à la fois. Prenez le temps de relire l’énoncé avant de répondre.</p><div className="side-note-rule" /><div className="session-meta"><div><Timer size={15} /><span>~ 5 min</span></div><div><Target size={15} /><span>2 notions ciblées</span></div></div></aside>
      </section>
      <footer className="quiz-footer"><span><FileText size={13} /> Contexte de démonstration : Complexité et tris.pdf</span><span>Questions de démonstration — elles ne proviennent pas encore de l'API.</span></footer>
    </div>
  )
}

type ResultsPageProps = { answers: QuizAnswers; onRestart: () => void; onNewQuiz: () => void }

function ResultsPage({ answers, onRestart, onNewQuiz }: ResultsPageProps) {
  const correctCount = demoQuestions.filter((question) => answers[question.id] === question.correctIndex).length
  const answeredCount = demoQuestions.filter((question) => answers[question.id] !== undefined).length
  const incorrectQuestions = demoQuestions.filter((question) => answers[question.id] !== question.correctIndex)
  const percentage = Math.round((correctCount / demoQuestions.length) * 100)
  const message = percentage === 100 ? 'Excellent travail. Votre maîtrise est solide sur ces notions.' : percentage >= 66 ? 'Très bon départ. Une courte reprise des notions ciblées vous fera progresser.' : 'Chaque erreur est une piste utile. Reprenez les notions ciblées et retentez le quiz.'

  return (
    <div className="results-view">
      <section className="results-intro"><div><div className="eyebrow"><span className="eyebrow-line" /> SESSION TERMINÉE</div><h1>Vos résultats<span className="heading-dot">.</span></h1><p>Voici le bilan de votre quiz d’Algorithmique.</p></div><div className="demo-label"><span className="demo-dot" /> Résultats de démonstration</div></section>
      <section className="results-hero"><div className="score-ring" style={{ '--score': `${percentage * 3.6}deg` } as CSSProperties}><div><strong>{percentage}<small>%</small></strong><span>score</span></div></div><div className="results-message"><span className="results-kicker"><CheckCircle2 size={15} /> QUIZ TERMINÉ</span><h2>{correctCount} bonne{correctCount > 1 ? 's' : ''} réponse{correctCount > 1 ? 's' : ''} sur {demoQuestions.length}</h2><p>{message}</p><div className="result-actions"><button className="primary-action compact" onClick={onRestart}><RotateCcw size={16} /> Recommencer</button><button className="outline-action" onClick={onNewQuiz}>Générer un nouveau quiz <ArrowRight size={16} /></button></div></div></section>
      <div className="results-grid"><section className="stats-card"><div className="stat-item"><span className="stat-icon purple"><Target size={16} /></span><div><strong>{correctCount}</strong><span>Réponses correctes</span></div></div><div className="stat-item"><span className="stat-icon coral"><XCircle size={16} /></span><div><strong>{demoQuestions.length - correctCount}</strong><span>Réponses incorrectes</span></div></div><div className="stat-item"><span className="stat-icon green"><Timer size={16} /></span><div><strong>~ 5 min</strong><span>Temps estimé</span></div></div></section><section className="notions-review"><div className="section-title"><div><h2>Notions à retravailler</h2><p>Les points à revoir en priorité.</p></div><span className="review-count">{incorrectQuestions.length}</span></div>{incorrectQuestions.length === 0 ? <div className="positive-empty"><CheckCircle2 size={20} /><div><strong>Tout est maîtrisé pour le moment.</strong><p>Aucune notion à retravailler dans ce quiz.</p></div></div> : <div className="review-list">{Array.from(new Set(incorrectQuestions.map((question) => question.notion))).map((notion) => <div className="review-row" key={notion}><span className="review-bullet"><Target size={14} /></span><span>{notion}</span><span className="review-tag">À revoir</span></div>)}</div>}</section></div>
      <section className="correction-card"><div className="section-title"><div><h2>Correction du quiz</h2><p>{answeredCount} réponse{answeredCount > 1 ? 's' : ''} donnée{answeredCount > 1 ? 's' : ''} sur {demoQuestions.length}</p></div><span className="correction-source"><FileText size={14} /> Complexité et tris.pdf</span></div><div className="correction-list">{demoQuestions.map((question) => { const selected = answers[question.id]; const isCorrect = selected === question.correctIndex; return <article className={`correction-row ${isCorrect ? 'is-correct' : 'is-incorrect'}`} key={question.id}><div className="correction-status">{isCorrect ? <CheckCircle2 size={18} /> : <XCircle size={18} />}</div><div className="correction-content"><div className="correction-meta"><span>Question {question.number}</span><span>{question.notion}</span></div><h3>{question.prompt}</h3><div className="correction-answers"><div><span>Votre réponse</span><strong className={selected === undefined ? 'unanswered' : ''}>{selected === undefined ? 'Non répondue' : `${String.fromCharCode(65 + selected)}. ${question.options[selected]}`}</strong></div><div><span>Bonne réponse</span><strong>{String.fromCharCode(65 + question.correctIndex)}. {question.options[question.correctIndex]}</strong></div></div><p className="explanation">{question.explanation}</p></div></article> })}</div></section>
      <p className="results-disclaimer"><CircleHelp size={14} /> Résultats de démonstration — ils ne sont pas encore enregistrés dans votre compte.</p>
    </div>
  )
}

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [view, setView] = useState<View>('generate')
  const [questionIndex, setQuestionIndex] = useState(0)
  const [answers, setAnswers] = useState<QuizAnswers>({})
  const [quizFinished, setQuizFinished] = useState(false)
  const [subjectId, setSubjectId] = useState<SubjectId>('algo')
  const [documentId, setDocumentId] = useState('tris')
  const [difficulty, setDifficulty] = useState<Difficulty>('Intermédiaire')
  const [questionCount, setQuestionCount] = useState(10)
  const [selectedNotions, setSelectedNotions] = useState<string[]>(['Notation grand O', 'Tri fusion'])
  const [submitted, setSubmitted] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [isDraggingFile, setIsDraggingFile] = useState(false)
  const [localSelectionNotice, setLocalSelectionNotice] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const localNoticeRef = useRef<HTMLDivElement>(null)

  const subject = demoSubjects.find((item) => item.id === subjectId)!
  const document = subject.documents.find((item) => item.id === documentId) ?? subject.documents[0]
  const notions = notionsBySubject[subjectId]
  const estimatedTime = Math.max(5, Math.round(questionCount * (difficulty === 'Difficile' ? 1.8 : difficulty === 'Facile' ? 1.1 : 1.4)))

  const scopeLabel = selectedNotions.length === 0 ? 'Toutes les notions du document' : `${selectedNotions.length} notion${selectedNotions.length > 1 ? 's' : ''} sélectionnée${selectedNotions.length > 1 ? 's' : ''}`
  const completion = useMemo(() => [subjectId, documentId, difficulty, questionCount].filter(Boolean).length, [subjectId, documentId, difficulty, questionCount])

  function changeSubject(next: SubjectId) {
    const nextSubject = demoSubjects.find((item) => item.id === next)!
    setSubjectId(next)
    setDocumentId(nextSubject.documents[0].id)
    setSelectedNotions([])
    setSubmitted(false)
  }

  function toggleNotion(notion: string) {
    setSelectedNotions((current) => current.includes(notion) ? current.filter((item) => item !== notion) : [...current, notion])
    setSubmitted(false)
  }

  function validateAndSelectFile(file: File | undefined) {
    if (!file) return
    setUploadError(null)
    setLocalSelectionNotice(false)
    const looksLikePdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
    if (!looksLikePdf) {
      setUploadedFile(null)
      setUploadError('Ce fichier n’est pas un PDF. Choisissez un fichier au format .pdf.')
      return
    }
    if (file.size > MAX_PDF_SIZE) {
      setUploadedFile(null)
      setUploadError(`Ce fichier dépasse la limite de 15 Mio (${formatFileSize(file.size)}). Choisissez un PDF plus léger.`)
      return
    }
    setUploadedFile(file)
    setSubmitted(false)
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    validateAndSelectFile(event.target.files?.[0])
    event.target.value = ''
  }

  function handleFileDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setIsDraggingFile(false)
    validateAndSelectFile(event.dataTransfer.files[0])
  }

  function handleDropzoneKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.target !== event.currentTarget) return
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      fileInputRef.current?.click()
    }
  }

  function removeUploadedFile() {
    setUploadedFile(null)
    setUploadError(null)
    setLocalSelectionNotice(false)
  }

  function continueWithDemo() {
    setUploadedFile(null)
    setUploadError(null)
    setLocalSelectionNotice(false)
    startDemoQuiz()
  }

  function startDemoQuiz() {
    setSubmitted(false)
    setAnswers({})
    setQuestionIndex(0)
    setQuizFinished(false)
    setView('quiz')
    setSidebarOpen(false)
  }

  function showLocalPdfNotice() {
    setLocalSelectionNotice(true)
    window.setTimeout(() => {
      localNoticeRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      localNoticeRef.current?.focus()
    }, 0)
  }

  function handleSubmit() {
    if (!subjectId || !documentId) return
    if (uploadedFile) {
      showLocalPdfNotice()
      return
    }
    startDemoQuiz()
  }

  function restartQuiz() {
    setAnswers({})
    setQuestionIndex(0)
    setQuizFinished(false)
    setView('quiz')
  }

  function goToGenerate() {
    setSubmitted(false)
    setView('generate')
    setSidebarOpen(false)
  }

  function goToResults() {
    if (quizFinished) {
      setView('results')
      setSidebarOpen(false)
      return
    }
    setSidebarOpen(false)
    setNotice('Terminez un quiz de démonstration pour consulter ses résultats.')
  }

  function goToAdmin() {
    setView('admin')
    setSidebarOpen(false)
  }

  const currentQuestion = demoQuestions[questionIndex]

  function selectAnswer(index: number) {
    setAnswers((current) => ({ ...current, [currentQuestion.id]: index }))
  }

  function previousQuestion() {
    setQuestionIndex((current) => Math.max(0, current - 1))
  }

  function nextQuestion() {
    setQuestionIndex((current) => Math.min(demoQuestions.length - 1, current + 1))
  }

  function finishQuiz() {
    setQuizFinished(true)
    setView('results')
    setSidebarOpen(false)
  }

  function showUnimplemented(label: string) {
    setNotice(`${label} n'est pas encore disponible dans cette version.`)
    setSidebarOpen(false)
  }

  return (
    <div className="app-shell">
      <button className={`mobile-scrim ${sidebarOpen ? 'is-visible' : ''}`} onClick={() => setSidebarOpen(false)} aria-label="Fermer le menu" />
      <aside className={`sidebar ${sidebarOpen ? 'is-open' : ''}`}>
        <div className="brand"><div className="brand-mark"><Sparkles size={17} /></div><span>Study<span>Nova</span></span></div>
        <div className="student-space"><div className="tiny-dot" /> ESPACE ÉTUDIANT</div>
        <nav className="nav" aria-label="Navigation principale">
          {navItems.map(({ label, icon: Icon, destination }) => {
            const active = view === destination
            const onClick = destination === 'generate'
              ? goToGenerate
              : destination === 'quiz'
                ? startDemoQuiz
                : destination === 'results'
                  ? goToResults
                  : goToAdmin
            return <button key={label} className={`nav-item ${active ? 'active' : ''}`} onClick={onClick} aria-current={active ? 'page' : undefined}>
              <Icon size={18} strokeWidth={active ? 2.4 : 1.9} /><span>{label}</span>{active && <span className="nav-pill">En cours</span>}
            </button>
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="upgrade-card"><div className="upgrade-icon"><Rocket size={17} /></div><strong>Votre espace évolue</strong><p>Les fonctionnalités de suivi arrivent bientôt.</p><button onClick={() => showUnimplemented('Les nouveautés')}>Découvrir <ArrowRight size={14} /></button></div>
          <div className="profile"><div className="avatar">CM</div><div className="profile-copy"><strong>Camille Martin</strong><span>Étudiante · Université</span></div><button className="icon-button" aria-label="Plus d'options" onClick={() => setNotice('Le menu du profil sera disponible prochainement.')}><MoreHorizontal size={18} /></button></div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar"><button className="menu-button" onClick={() => setSidebarOpen(true)} aria-label="Ouvrir le menu"><Menu size={21} /></button><div className="breadcrumbs"><span>{view === 'admin' ? 'Administration' : 'Quiz'}</span><span className="slash">/</span><strong>{view === 'generate' ? 'Générer un quiz' : view === 'quiz' ? 'Passer un quiz' : view === 'admin' ? 'Espace admin' : 'Résultats'}</strong></div><div className="topbar-right"><span className="academic-year">2026 — 2027</span><div className="top-avatar">CM</div><button className="top-chevron" aria-label="Menu du compte" onClick={() => setNotice('Le menu du compte sera disponible prochainement.')}><ChevronDown size={16} /></button></div></header>

        <div className="page-wrap">
          {view === 'generate' ? <>
          <section className="page-intro"><div><div className="eyebrow"><span className="eyebrow-line" /> NOUVEAU QUIZ</div><h1>Générer un quiz<span className="heading-dot">.</span></h1><p>Transformez vos cours en une session de révision ciblée, en quelques instants.</p></div><div className="demo-label"><span className="demo-dot" /> Données de démonstration</div></section>

          <section className="stepper" aria-label="Progression de configuration">
            <div className="step is-current"><span className="step-number">1</span><div><strong>Source</strong><small>Choisissez votre cours</small></div></div><div className="step-line is-filled" /><div className="step"><span className="step-number">2</span><div><strong>Paramètres</strong><small>Personnalisez le quiz</small></div></div><div className="step-line" /><div className="step"><span className="step-number">3</span><div><strong>Prêt à réviser</strong><small>Votre session vous attend</small></div></div><div className="step-progress"><span>{completion}/4</span><small>configuré</small></div>
          </section>

          <div className="workspace-grid">
            <div className="form-column">
              <section className="card configuration-card"><div className="card-heading"><div><h2>Construisez votre session</h2><p>Une question à la fois, autour de ce qui compte.</p></div><div className="heading-icon"><PanelLeftOpen size={19} /></div></div>
                <div className="form-section"><label htmlFor="subject">Matière</label><p className="field-help">Sur quelle matière souhaitez-vous vous entraîner ?</p><div className="select-wrap"><select id="subject" value={subjectId} onChange={(event) => changeSubject(event.target.value as SubjectId)}>{demoSubjects.map((item) => <option value={item.id} key={item.id}>{item.label}</option>)}</select><ChevronDown size={17} /></div></div>
                <div className="form-section"><label htmlFor="document">Document PDF</label><p className="field-help">Choisissez une source de démonstration ou préparez votre futur PDF.</p><div className={`select-wrap file-select ${uploadedFile ? 'is-locked' : ''}`}><FileText size={17} /><select id="document" value={document.id} disabled={Boolean(uploadedFile)} onChange={(event) => { setDocumentId(event.target.value); setSubmitted(false) }}>{subject.documents.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select><ChevronDown size={17} /></div><div className="file-meta"><span>{uploadedFile ? 'PDF local sélectionné' : `${document.pages} pages`}</span><span className="meta-separator" /><span>{uploadedFile ? 'Retirez-le pour choisir un document existant' : 'Source de démonstration — non analysée par l’API'}</span>{!uploadedFile && <Check size={14} />}</div></div>
                <div className="form-section"><div className="label-row"><div><label>Notions à réviser <span className="optional">Optionnel</span></label><p className="field-help">Ciblez les notions où vous voulez progresser.</p></div><button className="text-button" onClick={() => setSelectedNotions(selectedNotions.length === notions.length ? [] : notions)}>{selectedNotions.length === notions.length ? 'Réinitialiser' : 'Tout sélectionner'} <Plus size={14} /></button></div><div className="notion-grid" role="group" aria-label="Notions à réviser">{notions.map((notion) => <button key={notion} type="button" className={`notion-chip ${selectedNotions.includes(notion) ? 'selected' : ''}`} onClick={() => toggleNotion(notion)} aria-pressed={selectedNotions.includes(notion)}>{selectedNotions.includes(notion) && <Check size={14} />}{notion}</button>)}</div></div>
                <div className="demo-scope-note"><CircleHelp size={14} /><span><strong>Démonstration fixe :</strong> les choix ci-dessus personnalisent cette configuration, mais ne modifient pas encore les 3 questions Algorithmique proposées localement.</span></div><div className="form-divider" />
                <div className="form-section"><label>Difficulté</label><p className="field-help">Adaptez l'effort à votre niveau du moment.</p><div className="segmented" role="group" aria-label="Difficulté">{(['Facile', 'Intermédiaire', 'Difficile'] as Difficulty[]).map((level) => <button key={level} type="button" className={difficulty === level ? 'selected' : ''} onClick={() => { setDifficulty(level); setSubmitted(false) }} aria-pressed={difficulty === level}>{level}</button>)}</div></div>
                <div className="form-section last"><label>Nombre de questions</label><p className="field-help">Une session courte est souvent plus efficace.</p><div className="count-options" role="group" aria-label="Nombre de questions">{[5, 10, 15, 20].map((count) => <button key={count} type="button" className={questionCount === count ? 'selected' : ''} onClick={() => { setQuestionCount(count); setSubmitted(false) }} aria-pressed={questionCount === count}><strong>{count}</strong><span>questions</span></button>)}</div></div>
                <div className="upload-section"><div className="upload-heading"><div><label htmlFor="pdf-upload-input">Importer un nouveau PDF</label><p className="field-help">Ajoutez un support local pour préparer une future génération.</p></div><span className="upload-limit">PDF · 15 Mio max.</span></div><input ref={fileInputRef} id="pdf-upload-input" className="visually-hidden-file" type="file" accept="application/pdf,.pdf" aria-describedby="pdf-upload-help" onChange={handleFileChange} />{uploadedFile ? <div className="uploaded-file-card" role="status" aria-live="polite"><div className="uploaded-file-icon"><FileText size={19} /></div><div className="uploaded-file-copy"><strong>{uploadedFile.name}</strong><span>{formatFileSize(uploadedFile.size)} · PDF valide</span><em><span className="local-status-dot" /> Sélectionné localement — en attente de l’API</em></div><div className="uploaded-file-actions"><button type="button" className="replace-file-button" onClick={() => fileInputRef.current?.click()}><RefreshCw size={14} /> Remplacer</button><button type="button" className="remove-file-button" onClick={removeUploadedFile} aria-label={`Retirer ${uploadedFile.name}`}><Trash2 size={15} /></button></div></div> : <div className={`upload-dropzone ${isDraggingFile ? 'is-dragging' : ''}`} role="group" tabIndex={0} aria-label="Zone de dépôt pour un fichier PDF" onKeyDown={handleDropzoneKeyDown} onDragEnter={(event) => { event.preventDefault(); setIsDraggingFile(true) }} onDragOver={(event) => event.preventDefault()} onDragLeave={() => setIsDraggingFile(false)} onDrop={handleFileDrop}><div className="upload-drop-icon"><Upload size={19} /></div><div><strong>Glissez votre PDF ici</strong><span>ou choisissez un fichier depuis votre ordinateur</span></div><button type="button" className="upload-button" onClick={() => fileInputRef.current?.click()}>Choisir un fichier</button></div>}{uploadError && <p className="upload-error" role="alert"><AlertCircle size={14} /> {uploadError}</p>}<p id="pdf-upload-help" className="upload-truth"><CircleHelp size={13} /> Le fichier reste local : FastAPI devra ensuite le sauvegarder, extraire son texte et préparer un quiz réel.</p></div>
              </section>
              {localSelectionNotice && <div ref={localNoticeRef} tabIndex={-1} className="local-api-notice" role="status" aria-live="polite"><div className="local-api-icon"><FileText size={18} /></div><div><strong>Génération depuis un PDF personnel non disponible : connexion API nécessaire</strong><p>Le PDF reste local et n’est ni analysé ni enregistré dans StudyNova.</p><button type="button" onClick={continueWithDemo}>Essayer un quiz de démonstration <ArrowRight size={14} /></button></div><button type="button" className="notice-close" onClick={() => setLocalSelectionNotice(false)} aria-label="Fermer"><X size={16} /></button></div>}
            </div>

            <aside className="side-column"><section className="summary-card"><div className="summary-art"><div className="orb orb-one" /><div className="orb orb-two" /><Sparkles className="summary-sparkle sparkle-one" size={17} /><Sparkles className="summary-sparkle sparkle-two" size={13} /><div className="summary-art-icon"><Lightbulb size={24} /></div><div className="api-chip"><span className="status-dot" /> Démo locale — API non connectée</div></div><div className="summary-body"><div className="summary-kicker"><span>VOTRE CONFIGURATION</span><span className="live-dot" /></div><h2>Un quiz sur mesure,<br /><em>pour avancer.</em></h2><dl><div><dt>Matière</dt><dd>{subject.label}</dd></div><div><dt>Document</dt><dd className="truncate">{uploadedFile ? uploadedFile.name : document.name}</dd></div><div><dt>Périmètre</dt><dd>{scopeLabel}</dd></div><div><dt>Difficulté</dt><dd>{difficulty}<span className={`level-dot ${difficulty.toLowerCase().replace('é', 'e')}`} /></dd></div><div><dt>Questions</dt><dd>{questionCount} QCM</dd></div><div><dt>Durée estimée</dt><dd><Clock3 size={15} /> {estimatedTime} min</dd></div></dl><button className="primary-action" onClick={handleSubmit}>Préparer mon quiz <ArrowRight size={18} /></button><p className="action-note"><CircleHelp size={14} /> Démo locale fixe : 3 questions Algorithmique, sans API.</p></div></section>
              <section className="insight-card"><div className="insight-icon"><BookOpen size={19} /></div><div><h3>À partir de vos documents</h3><p>Dans la version connectée, les questions pourront être ancrées dans le PDF choisi. Ici, la démo reste indépendante de la source sélectionnée.</p><span className="insight-link">Une révision plus intelligente <ArrowRight size={14} /></span></div></section>
            </aside>
          </div>
          <footer className="page-footer"><span><span className="footer-check">✓</span> Vos choix restent dans cette démo locale</span><span>Besoin d'aide ? <button onClick={() => setNotice('Le centre d’aide sera disponible prochainement.')}>Consulter le guide</button></span></footer>
          </> : view === 'quiz' ? <QuizPage question={currentQuestion} questionIndex={questionIndex} answers={answers} onAnswer={selectAnswer} onPrevious={previousQuestion} onNext={nextQuestion} onFinish={finishQuiz} onExit={goToGenerate} /> : view === 'admin' ? <AdminWorkspace /> : <ResultsPage answers={answers} onRestart={restartQuiz} onNewQuiz={goToGenerate} />}
        </div>
      </main>
      {notice && <div className="toast" role="status"><AlertCircle size={17} /><span>{notice}</span><button onClick={() => setNotice(null)} aria-label="Fermer la notification"><X size={15} /></button></div>}
    </div>
  )
}

export default App
