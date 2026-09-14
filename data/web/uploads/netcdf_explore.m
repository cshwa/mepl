ncid = netcdf.open(filename,'NC_NOWRITE');

 

%% Explore the Contents

[numdims,nvars,natts] = netcdf.inq(ncid);

 

%% Get Global attributes Information

for ii = 0:natts-1

    fieldname = netcdf.inqAttName(ncid, netcdf.getConstant('NC_GLOBAL'), ii);

    fileinfo.(fieldname) = netcdf.getAtt(ncid,netcdf.getConstant('NC_GLOBAL'), fieldname );

end

 

% allocate structure

dimension = repmat(struct('name', '', 'length', 0), numdims, 1);

 

for ii = 1:numdims

    [dimension(ii).name, dimension(ii).length] = netcdf.inqDim(ncid,ii-1);

 

    % padding name for table layout

    padlength   = min(0, length(dimension(ii).name));

    name_padded = [dimension(ii).name repmat(' ', padlength+1)];

 

    fprintf('%s\t\t%d\n', name_padded, dimension(ii).length);

end

 

%% Get the Data

for ii = 1:nvars

    [name, ~, ~, natts] = netcdf.inqVar(ncid,ii-1);

   

    % Get Variable Attributes

    tmpstruct = struct();

    for jj = 1:natts

        fieldname = netcdf.inqAttName(ncid, ii-1, jj-1);

        if strcmpi('_FillValue', fieldname), break; end
        tmpstruct.(fieldname) = netcdf.getAtt(ncid, ii-1, fieldname );

    end

 

    % Get raw data

    data = netcdf.getVar(ncid,ii-1);

   

    % Replace Missing Numbers (if necessary

    if (isfield(tmpstruct, 'missing_value') )

        data( data == tmpstruct.missing_value ) = NaN;

    end

   

    % Scale data (if necessary)

    if( isfield(tmpstruct, 'scale_factor') )

        data = double(data) * tmpstruct.scale_factor;

    end

   

    % Apply offset (if necessary)

    if( isfield(tmpstruct, 'add_offset') )

        data = data + tmpstruct.add_offset;

    end

   

    % Transpose data from column major to row major

    if( isnumeric(data) && ndims(data) > 2 )

        data = permute(data, [2 1 3:ndims(data)]);

    elseif ( isnumeric(data) && ndims(data) == 2 )

        data = data';

    end

% store attribute and data with appropriate name

    varinfoname = [name '_info'];

    assignin('caller', varinfoname, tmpstruct);

    assignin('caller', name, data);

end

 

%% Close File

netcdf.close(ncid);

 