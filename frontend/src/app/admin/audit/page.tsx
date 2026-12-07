"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/features/auth/contexts/AuthContext";
import { getAuditLogs } from "@/features/profile/api/governance";
import type { AuditLogEntry } from "@/shared/types/api";

type Filter = "all" | "allowed" | "denied";

const ACTION_LABELS: Record<string, string> = {
    tracker_list: "Перегляд відстежень",
    tracker_create: "Створення відстеження",
    tracker_delete: "Видалення відстеження",
    consent_grant: "Надання згоди",
    consent_revoke: "Відкликання згоди",
    notification_send: "Надсилання сповіщення",
    data_quality_reject: "Відхилено перевіркою якості",
    admin_access: "Доступ до адмін-розділу",
    audit_log_read: "Перегляд журналу аудиту"
};

export default function AdminAuditPage() {
    const { isAuthenticated } = useAuth();
    const [filter, setFilter] = useState<Filter>("all");
    const [rows, setRows] = useState<AuditLogEntry[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (!isAuthenticated) {
            setLoading(false);
            return;
        }
        setLoading(true);
        setError(null);
        getAuditLogs(filter === "all" ? undefined : filter, 200)
            .then(setRows)
            .catch((e: unknown) => {
                const msg = e instanceof Error ? e.message : String(e);
                setError(msg.includes("API 403")
                    ? "Доступ заборонено: розділ доступний лише адміністраторам. Спробу записано в журнал аудиту."
                    : "Не вдалося завантажити журнал аудиту.");
                setRows([]);
            })
            .finally(() => setLoading(false));
    }, [isAuthenticated, filter]);

    if (!isAuthenticated) {
        return (
            <main className="audit-page">
                <p>Увійдіть, щоб переглянути цю сторінку. <Link href="/login">Увійти</Link></p>
            </main>
        );
    }

    return (
        <main className="audit-page">
            <header className="audit-header">
                <div>
                    <h1>Журнал аудиту</h1>
                    <p className="muted">Хто і коли звертався до даних: дозволені та заборонені дії.</p>
                </div>
                <div className="filters" role="tablist" aria-label="Фільтр за результатом">
                    {(["all", "allowed", "denied"] as Filter[]).map((f) => (
                        <button
                            key={f}
                            type="button"
                            className={filter === f ? "active" : ""}
                            onClick={() => setFilter(f)}
                        >
                            {f === "all" ? "Усі" : f === "allowed" ? "Дозволено" : "Заборонено"}
                        </button>
                    ))}
                </div>
            </header>

            {loading && <p className="muted">Завантаження…</p>}
            {error && <div className="error">{error}</div>}

            {!loading && !error && (
                rows.length === 0 ? (
                    <p className="muted">Записів немає.</p>
                ) : (
                    <div className="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>Час</th>
                                    <th>Користувач</th>
                                    <th>Дія</th>
                                    <th>Ресурс</th>
                                    <th>Результат</th>
                                    <th>Деталі</th>
                                    <th>IP</th>
                                </tr>
                            </thead>
                            <tbody>
                                {rows.map((r) => (
                                    <tr key={r.id}>
                                        <td>{new Date(r.created_at).toLocaleString("uk-UA")}</td>
                                        <td>{r.actor_id ?? "система"}</td>
                                        <td>{ACTION_LABELS[r.action] ?? r.action}</td>
                                        <td className="mono">{r.resource}</td>
                                        <td>
                                            <span className={`badge ${r.result}`}>
                                                {r.result === "allowed" ? "дозволено" : "заборонено"}
                                            </span>
                                        </td>
                                        <td>{r.detail ?? "—"}</td>
                                        <td className="mono">{r.ip ?? "—"}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )
            )}

            <style jsx>{`
                .audit-page {
                    max-width: 1200px;
                    margin: 0 auto;
                    padding: 2.5rem 1.5rem 4rem;
                }
                .audit-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: flex-end;
                    gap: 1rem;
                    flex-wrap: wrap;
                    margin-bottom: 1.5rem;
                }
                h1 {
                    margin: 0 0 0.25rem;
                    color: #26180c;
                }
                .muted {
                    color: #6b5a4b;
                    margin: 0;
                }
                .filters {
                    display: flex;
                    gap: 0.5rem;
                }
                .filters button {
                    padding: 0.5rem 1rem;
                    border-radius: 999px;
                    border: 1.5px solid #e9d3b4;
                    background: white;
                    color: #6b5a4b;
                    font-weight: 600;
                    cursor: pointer;
                }
                .filters button.active {
                    background: #cf5f28;
                    border-color: #cf5f28;
                    color: white;
                }
                .error {
                    padding: 1rem 1.25rem;
                    border-radius: 14px;
                    background: #fdecea;
                    color: #b42318;
                }
                .table-wrap {
                    overflow-x: auto;
                    background: white;
                    border: 1px solid #e9d3b4;
                    border-radius: 20px;
                }
                table {
                    width: 100%;
                    border-collapse: collapse;
                    font-size: 0.9rem;
                }
                th, td {
                    text-align: left;
                    padding: 0.7rem 1rem;
                    border-bottom: 1px solid #f3e6d4;
                    vertical-align: top;
                }
                th {
                    color: #6b5a4b;
                    font-weight: 700;
                    background: #fbf6ef;
                }
                .mono {
                    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
                    font-size: 0.82rem;
                }
                .badge {
                    display: inline-block;
                    padding: 2px 10px;
                    border-radius: 999px;
                    font-weight: 700;
                    font-size: 0.78rem;
                }
                .badge.allowed {
                    background: #e7f6ec;
                    color: #1e7b3c;
                }
                .badge.denied {
                    background: #fdecea;
                    color: #b42318;
                }
            `}</style>
        </main>
    );
}
