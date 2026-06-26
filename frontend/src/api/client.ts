export class ApiError extends Error {
	public readonly status: number;

	public constructor(message: string, status: number) {
		super(message);
		this.status = status;
	}
}

function buildQuery(params?: Record<string, string>): string {
	if (!params) {
		return '';
	}

	const search = new URLSearchParams();
	Object.entries(params).forEach(([key, value]) => {
		if (value.trim().length > 0) {
			search.set(key, value);
		}
	});

	const queryString = search.toString();
	return queryString ? `?${queryString}` : '';
}

export async function apiFetch<T>(
	path: string,
	init?: RequestInit,
	params?: Record<string, string>,
): Promise<T> {
	const response = await fetch(`/api${path}${buildQuery(params)}`, {
		...init,
		credentials: 'include',
		headers: {
			'Content-Type': 'application/json',
			...(init?.headers ?? {}),
		},
	});

	if (!response.ok) {
		let detail = `Request failed with status ${response.status}`;
		try {
			const body = (await response.json()) as { detail?: string };
			if (body.detail) {
				detail = body.detail;
			}
		} catch {
			// keep fallback message
		}
		throw new ApiError(detail, response.status);
	}

	return (await response.json()) as T;
}
