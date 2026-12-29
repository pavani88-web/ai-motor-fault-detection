% Independent check of the Python FFT and envelope code.
% In MATLAB, open the project's "matlab" folder and run: check_spectra
% It needs no toolboxes. It uses file 105 (inner race fault, 0.007 inch, 0 hp).

rate = 12000;      % samples per second
n = 4096;          % one window
band = [2000 5000];

contents = load(fullfile('..', 'data', 'raw', '105.mat'));
x = contents.X105_DE_time(1:n);
x = x(:) - mean(x);
frequency = (0:n-1)' * rate / n;
half = 1:(n/2 + 1);

% Ordinary FFT, with both ends faded to zero.
fade = 0.5 - 0.5 * cos(2 * pi * (0:n-1)' / (n - 1));
fft_amplitude = 2 * abs(fft(x .* fade)) / sum(fade);

% Envelope by a different method from Python. Python uses a Butterworth filter and
% the Hilbert transform. Here, everything outside the band is set to zero in the FFT.
% Keeping only positive frequencies, doubled, gives the envelope after the inverse FFT.
X = fft(x);
X(frequency < band(1) | frequency > band(2)) = 0;
outline = abs(ifft(2 * X));
outline = outline - mean(outline);
envelope_amplitude = 2 * abs(fft(outline .* fade)) / sum(fade);

file = fopen('matlab_spectra.csv', 'w');
fprintf(file, 'frequency_hz,fft,envelope\n');
fprintf(file, '%.10g,%.10g,%.10g\n', ...
    [frequency(half), fft_amplitude(half), envelope_amplitude(half)]');
fclose(file);
disp('Saved matlab_spectra.csv. Now run: python scripts/compare_matlab.py')
