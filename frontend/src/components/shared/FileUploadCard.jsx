import { useState, useRef } from 'react';
import { Upload, File, X, Loader2 } from 'lucide-react';
import { cn } from '../../lib/utils';
import { Button } from '../ui/Button';

export function FileUploadCard({ title, description, accept = '.pdf,.txt', multiple = false, onUpload, uploading, className = '' }) {
    const [files, setFiles] = useState([]);
    const [isDragOver, setIsDragOver] = useState(false);
    const inputRef = useRef(null);

    const handleDragOver = (e) => { e.preventDefault(); setIsDragOver(true); };
    const handleDragLeave = (e) => { e.preventDefault(); setIsDragOver(false); };
    const handleDrop = (e) => { e.preventDefault(); setIsDragOver(false); handleFiles(Array.from(e.dataTransfer.files)); };
    const handleFileInput = (e) => handleFiles(Array.from(e.target.files));
    const handleFiles = (newFiles) => setFiles(multiple ? prev => [...prev, ...newFiles] : newFiles.slice(0, 1));
    const removeFile = (i) => setFiles(prev => prev.filter((_, idx) => idx !== i));
    const handleUpload = () => files.length > 0 && onUpload?.(multiple ? files : files[0]);

    return (
        <div className={cn("bg-white border border-slate-200 rounded-xl shadow-sm", className)}>
            <div className="px-5 py-4 border-b border-slate-200">
                <h3 className="text-base font-semibold text-slate-900">{title}</h3>
                <p className="text-sm text-slate-500 mt-0.5">{description}</p>
            </div>
            <div className="p-5">
                <div
                    onDragOver={handleDragOver}
                    onDragLeave={handleDragLeave}
                    onDrop={handleDrop}
                    onClick={() => inputRef.current?.click()}
                    className={cn(
                        "border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-all",
                        isDragOver ? "border-violet-500 bg-violet-50" : "border-slate-200 hover:border-slate-300 hover:bg-slate-50"
                    )}
                >
                    <input ref={inputRef} type="file" accept={accept} multiple={multiple} onChange={handleFileInput} className="hidden" />
                    <div className="w-12 h-12 bg-slate-100 rounded-full flex items-center justify-center mx-auto">
                        <Upload className="w-5 h-5 text-slate-400" />
                    </div>
                    <p className="text-sm text-slate-600 mt-4"><span className="text-violet-600 font-medium">Click to upload</span> or drag and drop</p>
                    <p className="text-xs text-slate-400 mt-1">PDF or TXT files</p>
                </div>

                {files.length > 0 && (
                    <div className="mt-4 space-y-2">
                        {files.map((file, i) => (
                            <div key={i} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200">
                                <div className="flex items-center gap-3">
                                    <div className="w-8 h-8 bg-white rounded flex items-center justify-center border border-slate-200">
                                        <File className="w-4 h-4 text-violet-600" />
                                    </div>
                                    <div>
                                        <p className="text-sm font-medium text-slate-900">{file.name}</p>
                                        <p className="text-xs text-slate-400">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                                    </div>
                                </div>
                                <button onClick={(e) => { e.stopPropagation(); removeFile(i); }} className="p-1 hover:bg-slate-200 rounded">
                                    <X className="w-4 h-4 text-slate-400" />
                                </button>
                            </div>
                        ))}
                        <Button onClick={handleUpload} disabled={uploading} className="w-full mt-3 bg-violet-600 hover:bg-violet-700">
                            {uploading ? <><Loader2 className="w-4 h-4 animate-spin" />Processing...</> : <><Upload className="w-4 h-4" />Upload</>}
                        </Button>
                    </div>
                )}
            </div>
        </div>
    );
}
