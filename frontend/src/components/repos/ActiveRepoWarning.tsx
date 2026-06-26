interface ActiveRepoWarningProps {
	count: number;
	onCancel: () => void;
	onConfirm: () => void;
}

export function ActiveRepoWarning({ count, onCancel, onConfirm }: ActiveRepoWarningProps) {
	return (
		<div className="warning-overlay" role="dialog" aria-modal="true">
			<div className="warning-card">
				<h3>Recently Active Repositories</h3>
				<p>
					{count} selected repos were active in the last 14 days. Confirm to continue this risky
					action.
				</p>
				<div className="warning-actions">
					<button type="button" onClick={onCancel}>
						Cancel
					</button>
					<button type="button" onClick={onConfirm}>
						Proceed Anyway
					</button>
				</div>
			</div>
		</div>
	);
}
