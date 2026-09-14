function [mjr, mnr, th] = paxis(u, v)
%PCA Principal Component Analysis
%inputs: u, v  (1xn)
%outputs: mjr, mnr, th (radian)

% c = nancov([u; v]'); %2x2 
% c  = [uu uv; vu vv]
% c = [1 3; 2 4]; index
    
d = [u; v]; c = nancov(d');
[egvt, egvl] = eig(c); egvl = diag(egvl);

if egvl(1) >= egvl(2), 
    mjr = egvl(1); mnr = egvl(2); 
    th = atan2(egvt(2,1), egvt(1,1));
else, 
    mjr = egvl(2); mnr = egvl(1); 
    th = atan2(egvt(2,2), egvt(1,2));
end

%

%c = nancov([u v])