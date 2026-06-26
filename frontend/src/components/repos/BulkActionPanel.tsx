import { useMemo, useState } from 'react';

import { ApiError } from '@/api/client';
import { executeBulkAction, previewBulkAction } from '@/api/repos';
import { ActiveRepoWarning } from '@/components/repos/ActiveRepoWarning';
import { BulkPreview } from '@/components/repos/BulkPreview';
import type { BulkActionType, BulkPreviewRequest, BulkPreviewResponse } from '@/types/repo';

interface BulkActionPanelProps {
	selectedRepoNames: string[];
	onCompleted: () => void;
	onClose: () => void;
}

export function BulkActionPanel({ selectedRepoNames, onCompleted, onClose }: BulkActionPanelProps) {
	const [action, setAction] = useState<BulkActionType>('archive');
	const [visibility, setVisibility] = useState<'public' | 'private'>('private');
	const [topic, setTopic] = useState<string>('');
	const [preview, setPreview] = useState<BulkPreviewResponse | null>(null);
	const [error, setError] = useState<string | null>(null);
	const [isPreviewing, setIsPreviewing] = useState(false);
	const [isExecuting, setIsExecuting] = useState(false);
	const [pendingForce, setPendingForce] = useState(false);

	const requestPayload = useMemo<BulkPreviewRequest>(
		() => ({
			repo_names: selectedRepoNames,
			action,
			visibility: action === 'set_visibility' ? visibility : undefined,
			topic: action === 'add_topic' || action === 'remove_topic' ? topic : undefined,
		}),
		[selectedRepoNames, action, visibility, topic],
	);

	const recentCount =
		preview?.items.filter((item) => item.active_recently && item.will_change).length ?? 0;

	async function onPreview() {
		setError(null);
		setIsPreviewing(true);
		try {
			const response = await previewBulkAction(requestPayload);
			setPreview(response);
		} catch (caughtError) {
			setError((caughtError as Error).message);
		} finally {
			setIsPreviewing(false);
		}
	}

	async function onExecute(forceRecentActivity: boolean) {
		setError(null);
		setIsExecuting(true);
		try {
			await executeBulkAction({
				...requestPayload,
				force_recent_activity: forceRecentActivity,
			});
			setPreview(null);
			onCompleted();
		} catch (caughtError) {
			const apiError = caughtError as ApiError;
			if (apiError.status === 409) {
				setPendingForce(true);
			} else {
				setError(apiError.message);
			}
		} finally {
			setIsExecuting(false);
		}
	}

	return (
		<div className="bulk-sidebar">
			<div className="bulk-sidebar-header">
				<div>
					<h2>Bulk Actions</h2>
					<p>{selectedRepoNames.length} repositories selected.</p>
				</div>
				<button type="button" className="bulk-sidebar-close" onClick={onClose} aria-label="Close bulk actions">
					×
				</button>
			</div>

			<div className="filters-grid">
				<label>
					Action
					<select value={action} onChange={(event) => setAction(event.target.value as BulkActionType)}>
						<option value="archive">Archive</option>
						<option value="unarchive">Unarchive</option>
						<option value="set_visibility">Set visibility</option>
						<option value="add_topic">Add topic</option>
						<option value="remove_topic">Remove topic</option>
					</select>
				</label>
				{action === 'set_visibility' ? (
					<label>
						Visibility
						<select
							value={visibility}
							onChange={(event) => setVisibility(event.target.value as 'public' | 'private')}
						>
							<option value="private">Private</option>
							<option value="public">Public</option>
						</select>
					</label>
				) : null}
				{action === 'add_topic' || action === 'remove_topic' ? (
					<label>
						Topic
						<input value={topic} onChange={(event) => setTopic(event.target.value)} />
					</label>
				) : null}
			</div>

			<div className="filters-actions">
				<button type="button" disabled={isPreviewing || selectedRepoNames.length === 0} onClick={onPreview}>
					{isPreviewing ? 'Preparing preview...' : 'Preview changes'}
				</button>
			</div>

			{error ? <section className="panel panel-error">{error}</section> : null}

			{preview ? (
				<BulkPreview preview={preview} isExecuting={isExecuting} onExecute={() => onExecute(false)} />
			) : null}

			{pendingForce ? (
				<ActiveRepoWarning
					count={recentCount}
					onCancel={() => setPendingForce(false)}
					onConfirm={() => {
						setPendingForce(false);
						onExecute(true);
					}}
				/>
			) : null}
		</div>
	);
}