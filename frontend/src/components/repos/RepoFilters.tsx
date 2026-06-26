import { useFilterStore } from '@/store/filterStore';

export function RepoFilters() {
	const filters = useFilterStore((state) => state.filters);
	const setFilter = useFilterStore((state) => state.setFilter);
	const resetFilters = useFilterStore((state) => state.resetFilters);

	return (
		<div className="filters-grid">
			<label>
				Name
				<input value={filters.name} onChange={(event) => setFilter('name', event.target.value)} />
			</label>
			<label>
				Created from
				<input
					type="date"
					value={filters.createdFrom}
					onChange={(event) => setFilter('createdFrom', event.target.value)}
				/>
			</label>
			<label>
				Created to
				<input
					type="date"
					value={filters.createdTo}
					onChange={(event) => setFilter('createdTo', event.target.value)}
				/>
			</label>
			<div className="filters-actions filters-actions-full">
				<button type="button" onClick={resetFilters}>
					Reset filters
				</button>
			</div>
		</div>
	);
}
