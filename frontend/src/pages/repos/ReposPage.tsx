import { useEffect, useState } from 'react';

import { CollapsiblePanel } from '@/components/common/CollapsiblePanel';
import { RepoFilters } from '@/components/repos/RepoFilters';
import { BulkActionPanel } from '@/components/repos/BulkActionPanel';
import { RepoTable } from '@/components/repos/RepoTable';
import { useRepos } from '@/hooks/useRepos';
import { useFilterStore } from '@/store/filterStore';
import { useRepoSelectionStore } from '@/store/repoSelectionStore';

export function ReposPage() {
	const filters = useFilterStore((state) => state.filters);
	const selectedRepoNames = useRepoSelectionStore((state) => state.selectedRepoNames);
	const reposQuery = useRepos(filters);
	const [isBulkPanelOpen, setIsBulkPanelOpen] = useState(false);

	useEffect(() => {
		if (selectedRepoNames.length > 0) {
			setIsBulkPanelOpen(true);
		}
	}, [selectedRepoNames.length]);

	return (
		<div className="stack">
			<CollapsiblePanel title="Filters" defaultOpen subtitle="Search, narrow, and reset repository results">
				<RepoFilters />
			</CollapsiblePanel>

			{selectedRepoNames.length > 0 && isBulkPanelOpen ? (
				<BulkActionPanel
					selectedRepoNames={selectedRepoNames}
					onClose={() => setIsBulkPanelOpen(false)}
					onCompleted={() => {
						// keep selections and filters in sync after a successful execution
						useRepoSelectionStore.getState().clearSelection();
						reposQuery.refetch();
						setIsBulkPanelOpen(false);
					}}
				/>
			) : null}
			{reposQuery.error ? (
				<section className="panel panel-error">
					Could not load repositories. {(reposQuery.error as Error).message}
				</section>
			) : null}
			<RepoTable repos={reposQuery.data?.items ?? []} isLoading={reposQuery.isLoading} />
		</div>
	);
}
