import type { AuditLogEntry, ConsentItem, ConsentPurpose } from "@/shared/types/api";
import { apiFetch } from "@/lib/api/http";

/** Current user's consents (missing record on the backend = granted). */
export async function getMyConsents(): Promise<ConsentItem[]> {
    return apiFetch<ConsentItem[]>("/users/me/consents");
}

/** Grant or revoke consent for one purpose. */
export async function updateMyConsent(purpose: ConsentPurpose, granted: boolean): Promise<ConsentItem> {
    return apiFetch<ConsentItem>("/users/me/consents", {
        method: "PUT",
        body: JSON.stringify({ purpose, granted })
    });
}

/** Audit trail (admins only; backend answers 403 for other roles). */
export async function getAuditLogs(result?: "allowed" | "denied", limit = 100): Promise<AuditLogEntry[]> {
    const params = new URLSearchParams({ limit: String(limit) });
    if (result) params.set("result", result);
    return apiFetch<AuditLogEntry[]>(`/admin/audit-logs?${params.toString()}`);
}
