import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AppShell } from './components/layout/AppShell';
import { lazy, Suspense } from 'react';

const DashboardPage = lazy(() => import('./routes/DashboardPage'));
const PipelinePage = lazy(() => import('./routes/PipelinePage'));
const SamplesPage = lazy(() => import('./routes/SamplesPage'));
const SampleDetailPage = lazy(() => import('./routes/SampleDetailPage'));
const AdmixturePage = lazy(() => import('./routes/AdmixturePage'));
const PCAPage = lazy(() => import('./routes/PCAPage'));
const SelectionScanPage = lazy(() => import('./routes/SelectionScanPage'));
const PopulationsPage = lazy(() => import('./routes/PopulationsPage'));
const UploadPage = lazy(() => import('./routes/UploadPage'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function Loading() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="text-slate-400 text-sm">Loading...</div>
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<Suspense fallback={<Loading />}><DashboardPage /></Suspense>} />
            <Route path="pipeline" element={<Suspense fallback={<Loading />}><PipelinePage /></Suspense>} />
            <Route path="samples" element={<Suspense fallback={<Loading />}><SamplesPage /></Suspense>} />
            <Route path="samples/:sampleId" element={<Suspense fallback={<Loading />}><SampleDetailPage /></Suspense>} />
            <Route path="admixture" element={<Suspense fallback={<Loading />}><AdmixturePage /></Suspense>} />
            <Route path="pca" element={<Suspense fallback={<Loading />}><PCAPage /></Suspense>} />
            <Route path="selection" element={<Suspense fallback={<Loading />}><SelectionScanPage /></Suspense>} />
            <Route path="populations" element={<Suspense fallback={<Loading />}><PopulationsPage /></Suspense>} />
            <Route path="upload" element={<Suspense fallback={<Loading />}><UploadPage /></Suspense>} />
            <Route path="*" element={<div className="max-w-5xl mx-auto text-center py-20"><h1 className="text-2xl font-bold text-slate-900 mb-2">404</h1><p className="text-slate-500">Page not found.</p></div>} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
