export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col justify-center px-6 py-16">
      <div className="space-y-4">
        <span className="inline-block rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
          Topio v1 Scaffold
        </span>
        <h1 className="text-4xl font-bold tracking-tight text-slate-900">
          Print-Ready Study Notes, 9:16 Cheat Sheets &amp; CBSE Question Papers
        </h1>
        <p className="max-w-2xl text-base text-slate-600">
          Upload your textbook or syllabus PDFs, choose School (CBSE Classes 6–12) or College
          (UG / B.Tech), and generate structured Notes, PPTX decks, 9:16 Cheat Sheets, or
          blueprint-accurate CBSE Question Papers.
        </p>
      </div>
    </main>
  );
}
