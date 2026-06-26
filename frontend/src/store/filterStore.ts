import { create } from 'zustand';

import type { RepoFilters } from '@/types/repo';

interface FilterStore {
	filters: RepoFilters;
	setFilter: (key: keyof RepoFilters, value: string) => void;
	resetFilters: () => void;
}

const initialFilters: RepoFilters = {
	name: '',
	template: '',
	language: '',
	topic: '',
	createdFrom: '',
	createdTo: '',
};

export const useFilterStore = create<FilterStore>((set) => ({
	filters: initialFilters,
	setFilter: (key, value) =>
		set((state) => ({
			filters: {
				...state.filters,
				[key]: value,
			},
		})),
	resetFilters: () => set({ filters: initialFilters }),
}));
