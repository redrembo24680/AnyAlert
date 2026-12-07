"use client";

import { useEffect, useState } from "react";
import { getMyConsents, updateMyConsent } from "@/features/profile/api/governance";
import type { ConsentItem, ConsentPurpose } from "@/shared/types/api";

const PURPOSE_LABELS: Record<ConsentPurpose, { title: string; hint: string }> = {
    email_notifications: {
        title: "Сповіщення на email",
        hint: "Надсилати листи, коли спрацьовує тригер (зміна ціни, наявність тощо)."
    },
    telegram_notifications: {
        title: "Сповіщення в Telegram",
        hint: "Надсилати повідомлення в Telegram, якщо акаунт прив'язано."
    }
};

export function ConsentSection() {
    const [items, setItems] = useState<ConsentItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [pending, setPending] = useState<ConsentPurpose | null>(null);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        getMyConsents()
            .then(setItems)
            .catch(() => setError("Не вдалося завантажити налаштування згоди."))
            .finally(() => setLoading(false));
    }, []);

    async function toggle(item: ConsentItem) {
        setPending(item.purpose);
        setError(null);
        try {
            const updated = await updateMyConsent(item.purpose, !item.granted);
            setItems((prev) => prev.map((i) => (i.purpose === updated.purpose ? updated : i)));
        } catch {
            setError("Не вдалося зберегти зміну. Спробуйте ще раз.");
        } finally {
            setPending(null);
        }
    }

    return (
        <section className="consent-card">
            <h2>Згода на обробку даних</h2>
            <p className="consent-intro">
                Ви керуєте тим, для чого AnyAlert використовує ваші контактні дані. Відкликати згоду можна будь-коли.
            </p>

            {loading && <p className="consent-muted">Завантаження…</p>}

            {!loading && items.map((item) => {
                const label = PURPOSE_LABELS[item.purpose] ?? { title: item.purpose, hint: "" };
                return (
                    <div key={item.purpose} className="consent-row">
                        <div>
                            <div className="consent-title">{label.title}</div>
                            <div className="consent-muted">{label.hint}</div>
                            {item.updated_at && (
                                <div className="consent-muted">
                                    {item.granted ? "Надано" : "Відкликано"}: {new Date(item.updated_at).toLocaleString("uk-UA")}
                                </div>
                            )}
                        </div>
                        <label className="switch" aria-label={label.title}>
                            <input
                                type="checkbox"
                                checked={item.granted}
                                disabled={pending === item.purpose}
                                onChange={() => toggle(item)}
                            />
                            <span className="slider" />
                        </label>
                    </div>
                );
            })}

            {error && <div className="consent-error">❌ {error}</div>}

            <style jsx>{`
                .consent-card {
                    background: white;
                    border: 1px solid #e9d3b4;
                    border-radius: 24px;
                    padding: 2rem;
                    box-shadow: 0 10px 30px rgba(107, 90, 75, 0.05);
                }
                h2 {
                    font-size: 1.25rem;
                    margin: 0 0 0.5rem;
                    font-weight: 700;
                    color: #26180c;
                }
                .consent-intro {
                    margin: 0 0 1.25rem;
                    color: #6b5a4b;
                    font-size: 0.9rem;
                }
                .consent-row {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    gap: 1rem;
                    padding: 0.9rem 0;
                    border-top: 1px solid #f3e6d4;
                }
                .consent-title {
                    font-weight: 700;
                    color: #26180c;
                }
                .consent-muted {
                    font-size: 0.8rem;
                    color: #8a7866;
                    margin-top: 2px;
                }
                .consent-error {
                    margin-top: 1rem;
                    color: #b42318;
                    font-size: 0.9rem;
                }
                .switch {
                    position: relative;
                    display: inline-block;
                    width: 46px;
                    height: 26px;
                    flex-shrink: 0;
                    margin: 0;
                }
                .switch input {
                    opacity: 0;
                    width: 0;
                    height: 0;
                }
                .slider {
                    position: absolute;
                    inset: 0;
                    cursor: pointer;
                    background: #e9d3b4;
                    border-radius: 26px;
                    transition: background 0.2s;
                }
                .slider::before {
                    content: "";
                    position: absolute;
                    width: 20px;
                    height: 20px;
                    left: 3px;
                    top: 3px;
                    background: white;
                    border-radius: 50%;
                    transition: transform 0.2s;
                }
                .switch input:checked + .slider {
                    background: #cf5f28;
                }
                .switch input:checked + .slider::before {
                    transform: translateX(20px);
                }
                .switch input:disabled + .slider {
                    opacity: 0.6;
                    cursor: wait;
                }
            `}</style>
        </section>
    );
}
