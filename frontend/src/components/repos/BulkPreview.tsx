import type { BulkPreviewResponse } from '@/types/repo';

interface BulkPreviewProps {
	preview: BulkPreviewResponse;
	isExecuting: boolean;
	onExecute: () => void;
}

export function BulkPreview({ preview, isExecuting, onExecute }: BulkPreviewProps) {
	return (
		<section className="panel">
			<h2>Bulk Preview</h2>
			<p>
				Matched: {preview.matched_count} | Will change: {preview.change_count} | Skipped:{' '}
				{preview.skipped_count}
			</p>
			<table className="repo-table">
				<thead>
					<tr>
						<th>Repo</th>
						<th>Will Change</th>
						<th>Before</th>
						<th>After</th>
						<th>Risk Flags</th>
						<th>Skip Reason</th>
					</tr>
				</thead>
				<tbody>
					{preview.items.map((item) => (
						<tr key={item.repo_name}>
							<td>{item.repo_name}</td>
							<td>{item.will_change ? 'Yes' : 'No'}</td>
							<td>{JSON.stringify(item.before)}</td>
							<td>{JSON.stringify(item.after)}</td>
							<td>{item.risk_flags.join(', ') || '-'}</td>
							<td>{item.skipped_reason ?? '-'}</td>
						</tr>
					))}
				</tbody>
			</table>
			<div className="filters-actions">
				<button type="button" onClick={onExecute} disabled={isExecuting || preview.change_count === 0}>
					{isExecuting ? 'Executing...' : 'Execute Bulk Action'}
				</button>
			</div>
		</section>
	);
}
