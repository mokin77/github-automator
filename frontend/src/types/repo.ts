export interface RepoSummary {
	name: string;
	private: boolean;
	archived: boolean;
	template: string | null;
	language: string | null;
	topics: string[];
	created_at: string;
	pushed_at: string | null;
}

export interface RepoListResponse {
	total: number;
	items: RepoSummary[];
}

export interface RepoFilters {
	name: string;
	template: string;
	language: string;
	topic: string;
	createdFrom: string;
	createdTo: string;
}

export type BulkActionType =
	| 'archive'
	| 'unarchive'
	| 'set_visibility'
	| 'add_topic'
	| 'remove_topic';

export interface BulkPreviewRequest {
	repo_names: string[];
	action: BulkActionType;
	visibility?: 'public' | 'private';
	topic?: string;
}

export interface BulkPreviewItem {
	repo_name: string;
	before: Record<string, unknown>;
	after: Record<string, unknown>;
	will_change: boolean;
	risk_flags: string[];
	skipped_reason: string | null;
	active_recently: boolean;
}

export interface BulkPreviewResponse {
	matched_count: number;
	change_count: number;
	skipped_count: number;
	contains_recent_activity: boolean;
	items: BulkPreviewItem[];
}

export interface BulkExecuteRequest extends BulkPreviewRequest {
	force_recent_activity: boolean;
}

export interface BulkExecuteResponse {
	executed_count: number;
	skipped_count: number;
	items: BulkPreviewItem[];
}
